import json
from typing import Any, Dict, List
from datetime import datetime
from enum import Enum
import uuid

import requests
from fastapi import HTTPException
from sqlmodel import Session

from app.core.config import settings
from app.core.db import engine
from app.core.logger import app_logger


class TrafficLevel(str, Enum):
    """Traffic congestion levels for route analysis."""
    SMOOTH = "SMOOTH"
    LIGHT = "LIGHT" 
    MODERATE = "MODERATE"
    HEAVY = "HEAVY"
    SEVERE = "SEVERE"
    NO_DATA = "NO_DATA"


class GoogleRoutesAPIv2:
    """
    Google Routes API v2 client for traffic monitoring and jam detection.
    
    This class implements the computeRoutes method to get real-time traffic data,
    analyze traffic jams, and store results in the database.
    """
    
    def __init__(self):
        self.base_url = "https://routes.googleapis.com/directions/v2:computeRoutes"
        self.api_key = settings.GOOGLE_MAPS_API_KEY
        self.session = requests.Session()
        
        # Default headers for Routes API v2
        self.headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": "routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline,routes.legs.duration,routes.legs.distanceMeters,routes.legs.staticDuration,routes.travelAdvisory,routes.routeLabels"
        }
    
    def compute_route_with_traffic(
        self, 
        origin: Dict[str, Any], 
        destination: Dict[str, Any],
        departure_time: datetime = None,
        route_preference: str = "TRAFFIC_AWARE"
    ) -> Dict[str, Any]:
        """
        Compute route using Google Routes API v2 with traffic data.
        
        Args:
            origin: Origin location {"latitude": float, "longitude": float}
            destination: Destination location {"latitude": float, "longitude": float}
            departure_time: When to depart (defaults to now)
            route_preference: Route optimization preference
            
        Returns:
            Dict containing route data and traffic analysis
        """
        if not departure_time:
            departure_time = datetime.now()
        
        # Build request payload
        payload = {
            "origin": {
                "location": {
                    "latLng": {
                        "latitude": origin["latitude"],
                        "longitude": origin["longitude"]
                    }
                }
            },
            "destination": {
                "location": {
                    "latLng": {
                        "latitude": destination["latitude"],
                        "longitude": destination["longitude"]
                    }
                }
            },
            "travelMode": "DRIVE",
            "routingPreference": route_preference,
            "departureTime": departure_time.isoformat() + "Z",
            "computeAlternativeRoutes": False,
            "routeModifiers": {
                "avoidTolls": False,
                "avoidHighways": False,
                "avoidFerries": False
            },
            "languageCode": "ar",
            "units": "METRIC"
        }
        
        try:
            app_logger.info(f"Making Routes API v2 request: {origin} -> {destination}")
            
            response = self.session.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code != 200:
                app_logger.error(f"Routes API error: {response.status_code} - {response.text}")
                raise HTTPException(
                    status_code=400, 
                    detail=f"Failed to get route data: {response.status_code}"
                )
            
            route_data = response.json()
            app_logger.info("Successfully received route data from Routes API v2")
            
            # Add debugging for API response structure
            app_logger.debug(f"Route data keys: {route_data.keys() if isinstance(route_data, dict) else 'Not a dict'}")
            if isinstance(route_data, dict) and 'routes' in route_data:
                app_logger.debug(f"Number of routes: {len(route_data.get('routes', []))}")
            
            return self._process_route_response(route_data, origin, destination)
            
        except requests.exceptions.RequestException as e:
            app_logger.error(f"Network error calling Routes API: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Network error: {str(e)}")
        except Exception as e:
            app_logger.error(f"Unexpected error in Routes API call: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")
    
    def _process_route_response(
        self, 
        route_data: Dict[str, Any], 
        origin: Dict[str, Any], 
        destination: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process the route response and extract traffic information.
        
        Args:
            route_data: Raw response from Routes API
            origin: Origin coordinates
            destination: Destination coordinates
            
        Returns:
            Processed route data with traffic analysis
        """
        if not route_data.get("routes"):
            app_logger.warning(f"No routes found in API response. Response structure: {route_data.keys() if isinstance(route_data, dict) else type(route_data)}")
            return {
                "status": "NO_ROUTE_FOUND",
                "traffic_level": TrafficLevel.NO_DATA,
                "is_jammed": False,
                "origin": origin,
                "destination": destination,
                "api_response": route_data
            }
        
        try:
            route = route_data["routes"][0]  # Use first route
            app_logger.debug(f"Processing route with keys: {route.keys() if isinstance(route, dict) else type(route)}")
        except Exception as e:
            app_logger.error(f"Error accessing route data: {str(e)}")
            app_logger.error(f"Route data type: {type(route_data)}, Routes type: {type(route_data.get('routes', 'N/A'))}")
            return {
                "status": "PROCESSING_ERROR",
                "traffic_level": TrafficLevel.NO_DATA,
                "is_jammed": False,
                "origin": origin,
                "destination": destination,
                "api_response": route_data
            }
        
        # Extract duration data with type safety
        current_duration = route.get("duration", {})
        if isinstance(current_duration, dict):
            current_duration_seconds = int(current_duration.get("seconds", 0))
        elif isinstance(current_duration, str):
            # Handle case where duration is returned as string (e.g., "592s")
            try:
                current_duration_seconds = int(current_duration.rstrip('s'))
                app_logger.debug(f"Parsed string duration: {current_duration} -> {current_duration_seconds}s")
            except (ValueError, AttributeError):
                app_logger.warning(f"Could not parse duration string: {current_duration}")
                current_duration_seconds = 0
        else:
            # Handle other unexpected types
            app_logger.warning(f"Duration field is unexpected type: {type(current_duration)} = {current_duration}")
            current_duration_seconds = 0
        
        # Extract static duration (baseline without traffic)
        leg = route.get("legs", [{}])[0] if route.get("legs") else {}
        static_duration = leg.get("staticDuration", {}) if isinstance(leg, dict) else {}
        if isinstance(static_duration, dict):
            baseline_duration_seconds = int(static_duration.get("seconds", current_duration_seconds))
        elif isinstance(static_duration, str):
            # Handle case where staticDuration is returned as string (e.g., "366s")
            try:
                baseline_duration_seconds = int(static_duration.rstrip('s'))
                app_logger.debug(f"Parsed string staticDuration: {static_duration} -> {baseline_duration_seconds}s")
            except (ValueError, AttributeError):
                app_logger.warning(f"Could not parse staticDuration string: {static_duration}")
                baseline_duration_seconds = current_duration_seconds
        else:
            # Handle other unexpected types
            app_logger.warning(f"StaticDuration field is unexpected type: {type(static_duration)} = {static_duration}")
            baseline_duration_seconds = current_duration_seconds
        
        # Calculate traffic metrics
        traffic_analysis = self._analyze_traffic_conditions(
            current_duration_seconds,
            baseline_duration_seconds
        )
        
        # Extract additional route data with type safety
        distance_meters = route.get("distanceMeters", 0)
        polyline_data = route.get("polyline", {})
        polyline = polyline_data.get("encodedPolyline", "") if isinstance(polyline_data, dict) else ""
        
        # Check for travel advisories (speed reading alerts, etc.)
        travel_advisory = route.get("travelAdvisory", {})
        speed_reading_intervals = travel_advisory.get("speedReadingIntervals", []) if isinstance(travel_advisory, dict) else []
        
        return {
            "status": "ROUTE_FOUND",
            "origin": origin,
            "destination": destination,
            "current_duration_seconds": current_duration_seconds,
            "current_duration_text": self._format_duration(current_duration_seconds),
            "baseline_duration_seconds": baseline_duration_seconds,
            "baseline_duration_text": self._format_duration(baseline_duration_seconds),
            "distance_meters": distance_meters,
            "distance_text": self._format_distance(distance_meters),
            "polyline": polyline,
            "traffic_level": traffic_analysis["traffic_level"],
            "traffic_congestion_index": traffic_analysis["congestion_index"],
            "delay_percentage": traffic_analysis["delay_percentage"],
            "delay_minutes": traffic_analysis["delay_minutes"],
            "is_jammed": traffic_analysis["is_jammed"],
            "confidence_score": traffic_analysis["confidence_score"],
            "speed_reading_intervals": speed_reading_intervals,
            "travel_advisories": travel_advisory,
            "api_response": route_data,
            "processing_timestamp": datetime.now().isoformat()
        }
    
    def _analyze_traffic_conditions(
        self, 
        current_duration: int, 
        baseline_duration: int
    ) -> Dict[str, Any]:
        """
        Analyze traffic conditions based on duration comparison.
        
        Args:
            current_duration: Current duration with traffic (seconds)
            baseline_duration: Baseline duration without traffic (seconds)
            
        Returns:
            Traffic analysis results
        """
        if baseline_duration <= 0:
            baseline_duration = current_duration
        
        # Calculate delay metrics
        delay_seconds = max(0, current_duration - baseline_duration)
        delay_minutes = delay_seconds / 60
        delay_percentage = (delay_seconds / baseline_duration * 100) if baseline_duration > 0 else 0
        
        # Calculate congestion index (1.0 = no delay, higher = more congested)
        congestion_index = current_duration / baseline_duration if baseline_duration > 0 else 1.0
        
        # Determine traffic level based on delay percentage
        if delay_percentage < 5:
            traffic_level = TrafficLevel.SMOOTH
            is_jammed = False
            confidence = 0.95
        elif delay_percentage < 15:
            traffic_level = TrafficLevel.LIGHT
            is_jammed = False
            confidence = 0.90
        elif delay_percentage < 30:
            traffic_level = TrafficLevel.MODERATE
            is_jammed = True
            confidence = 0.85
        elif delay_percentage < 50:
            traffic_level = TrafficLevel.HEAVY
            is_jammed = True
            confidence = 0.80
        else:
            traffic_level = TrafficLevel.SEVERE
            is_jammed = True
            confidence = 0.75
        
        return {
            "traffic_level": traffic_level,
            "congestion_index": round(congestion_index, 3),
            "delay_percentage": round(delay_percentage, 1),
            "delay_minutes": round(delay_minutes, 1),
            "is_jammed": is_jammed,
            "confidence_score": confidence
        }
    
    def _format_duration(self, seconds: int) -> str:
        """Format duration in seconds to human readable format."""
        if seconds < 60:
            return f"{seconds} ثانية"
        elif seconds < 3600:
            minutes = seconds // 60
            return f"{minutes} دقيقة"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            if minutes > 0:
                return f"{hours} ساعة و {minutes} دقيقة"
            return f"{hours} ساعة"
    
    def _format_distance(self, meters: int) -> str:
        """Format distance in meters to human readable format."""
        if meters < 1000:
            return f"{meters} متر"
        else:
            kilometers = meters / 1000
            return f"{kilometers:.1f} كيلومتر"
    
    def monitor_road_traffic(
        self, 
        road_name: str,
        start_location: str, 
        end_location: str,
        road_id: uuid.UUID = None
    ) -> Dict[str, Any]:
        """
        Monitor traffic for a specific road and store results in database.
        
        Args:
            road_name: Name of the road
            start_location: Start coordinates "lat,lng"
            end_location: End coordinates "lat,lng"
            road_id: Optional road ID for database reference
            
        Returns:
            Traffic monitoring results
        """
        try:
            # Parse coordinates
            start_parts = start_location.split(',')
            end_parts = end_location.split(',')
            
            origin = {
                "latitude": float(start_parts[0].strip()),
                "longitude": float(start_parts[1].strip())
            }
            destination = {
                "latitude": float(end_parts[0].strip()),
                "longitude": float(end_parts[1].strip())
            }
            
            # Get route with traffic data
            route_result = self.compute_route_with_traffic(origin, destination)
            
            # Store in database if road_id provided
            if road_id:
                self._store_traffic_data(road_id, road_name, route_result)
            
            app_logger.info(f"Traffic monitoring completed for {road_name}: {route_result['traffic_level']}")
            
            return route_result
            
        except ValueError as e:
            app_logger.error(f"Invalid coordinates format for road {road_name}: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Invalid coordinates: {str(e)}")
        except Exception as e:
            app_logger.error(f"Error monitoring traffic for road {road_name}: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Traffic monitoring error: {str(e)}")
    
    def _store_traffic_data(
        self, 
        road_id: uuid.UUID, 
        road_name: str, 
        route_result: Dict[str, Any]
    ) -> None:
        """
        Store traffic monitoring data in the database.
        
        Args:
            road_id: Database road ID
            road_name: Name of the road
            route_result: Traffic monitoring results
        """
        try:
            from app.models.models import HistoryRoads
            
            session = Session(engine)
            
            # Create history record
            history_record = HistoryRoads(
                road_id=road_id,
                road_name=road_name,
                start_location=f"{route_result['origin']['latitude']},{route_result['origin']['longitude']}",
                end_location=f"{route_result['destination']['latitude']},{route_result['destination']['longitude']}",
                distance=route_result["distance_text"],
                duration=route_result["current_duration_text"],
                duration_in_traffic=route_result["current_duration_text"],
                duration_in_traffic_time=str(route_result["current_duration_seconds"]),
                duration_time=str(route_result["baseline_duration_seconds"]),
                polyline=route_result["polyline"],
                traffic_conditions=f"Traffic Level: {route_result['traffic_level']} (Delay: {route_result['delay_percentage']}%)",
                weather_conditions="Unknown",
                source="Google Routes API v2 - Traffic Monitoring",
                api_response=route_result["api_response"]
            )
            
            session.add(history_record)
            session.commit()
            session.refresh(history_record)
            
            app_logger.info(f"Stored traffic data for road {road_name} (ID: {road_id})")
            
        except Exception as e:
            app_logger.error(f"Failed to store traffic data for road {road_name}: {str(e)}")
            if session:
                session.rollback()
        finally:
            if session:
                session.close()
    
    def batch_monitor_roads(self, roads_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Monitor traffic for multiple roads efficiently.
        
        Args:
            roads_list: List of road dictionaries with keys: name, start, end, road_id
            
        Returns:
            Batch monitoring results
        """
        results = {
            "timestamp": datetime.now().isoformat(),
            "total_roads": len(roads_list),
            "processed_roads": 0,
            "jammed_roads": 0,
            "api_calls_used": 0,
            "roads_analysis": [],
            "traffic_summary": {
                "SMOOTH": 0,
                "LIGHT": 0,
                "MODERATE": 0,
                "HEAVY": 0,
                "SEVERE": 0,
                "NO_DATA": 0
            },
            "worst_jams": []
        }
        
        for road in roads_list:
            try:
                road_result = self.monitor_road_traffic(
                    road_name=road["name"],
                    start_location=road["start"],
                    end_location=road["end"],
                    road_id=road.get("road_id")
                )
                
                # Add to results
                results["roads_analysis"].append({
                    "road_name": road["name"],
                    "traffic_level": road_result["traffic_level"],
                    "delay_percentage": road_result["delay_percentage"],
                    "is_jammed": road_result["is_jammed"],
                    "current_duration_minutes": road_result["current_duration_seconds"] / 60,
                    "confidence_score": road_result["confidence_score"]
                })
                
                # Update counters
                results["processed_roads"] += 1
                results["api_calls_used"] += 1
                results["traffic_summary"][road_result["traffic_level"]] += 1
                
                if road_result["is_jammed"]:
                    results["jammed_roads"] += 1
                    results["worst_jams"].append({
                        "road_name": road["name"],
                        "delay_percentage": road_result["delay_percentage"],
                        "traffic_level": road_result["traffic_level"]
                    })
                
            except Exception as e:
                app_logger.error(f"Failed to process road {road['name']}: {str(e)}")
                results["roads_analysis"].append({
                    "road_name": road["name"],
                    "traffic_level": TrafficLevel.NO_DATA,
                    "error": str(e),
                    "is_jammed": False
                })
                results["traffic_summary"]["NO_DATA"] += 1
        
        # Sort worst jams by delay percentage
        results["worst_jams"] = sorted(
            results["worst_jams"], 
            key=lambda x: x["delay_percentage"], 
            reverse=True
        )[:10]  # Top 10 worst jams
        
        app_logger.info(f"Batch monitoring completed: {results['processed_roads']}/{results['total_roads']} roads, {results['jammed_roads']} jams detected")
        
        return results





def get_road_data(start: str, end: str):

    res = requests.get(f"https://maps.googleapis.com/maps/api/directions/json?origin={start}&destination={end}&mode=driving&traffic_model=optimistic&departure_time=now&language=ar&key={settings.GOOGLE_MAPS_API_KEY}")
    if res.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to get road data")
    json_data = json.loads(res.text)['routes']
    return json_data

# Create a global instance for easy access
google_routes_api = GoogleRoutesAPIv2()
