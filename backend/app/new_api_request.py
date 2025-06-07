"""
Google Maps Routes API Traffic Monitoring System

This module implements efficient traffic monitoring for 30 roads in Amman city
using Google Maps Routes API while staying within free tier limits (5,000 calls/month).

Implements Traffic Congestion Index (TCI) calculation and smart batching strategies
to minimize API usage while providing comprehensive traffic jam detection.
"""

import asyncio
import json
import math
import time
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.core.logger import app_logger as logger



class TrafficMonitoringAPI:
    """Advanced Google Maps Routes API client for scalable traffic monitoring."""
    
    def __init__(self):
        self.base_url = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
        self.api_key = settings.GOOGLE_MAPS_API_KEY
        self.timeout = 30.0
        self.max_elements_per_request = 625  # TRAFFIC_AWARE limit (25x25 max)
        
        # Scaling thresholds
        self.small_scale_threshold = 30    # Use matrix strategy
        self.medium_scale_threshold = 200  # Use hybrid strategy  
        self.large_scale_threshold = 1000  # Use distributed strategy
        
        # Headers for Google Maps API
        self.headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": "originIndex,destinationIndex,duration,staticDuration,status,condition"
        }

    async def monitor_roads_at_scale(self, roads_list: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Monitor roads for traffic jams with automatic scaling strategy selection.
        
        Scaling Strategies:
        - Small (1-30 roads): Single matrix API call
        - Medium (31-200 roads): Multiple optimized matrix calls
        - Large (200-1000 roads): Distributed batching with parallel processing
        - Enterprise (1000+ roads): Multi-region processing with caching
        
        Args:
            roads_list: List of roads with structure:
                [{"name": "Road Name", "start": "lat,lng", "end": "lat,lng"}, ...]
        
        Returns:
            Comprehensive traffic analysis with scaling metrics.
        """
        start_time = time.time()
        monitoring_session_id = str(uuid.uuid4())
        road_count = len(roads_list)
        
        try:
            logger.info(f"🚀 Starting scalable traffic monitoring session {monitoring_session_id}")
            logger.info(f"📊 Monitoring {road_count} roads - selecting optimal strategy...")
            
            # Step 1: Select scaling strategy based on road count
            strategy = self._select_scaling_strategy(road_count)
            logger.info(f"🎯 Selected strategy: {strategy['name']} (optimized for {road_count} roads)")
            
            # Step 2: Execute monitoring based on selected strategy
            if road_count <= self.small_scale_threshold:
                # Small scale: Use matrix approach
                unique_origins, unique_destinations, _ = self._analyze_locations(roads_list)
                api_response, api_calls_used = await self._monitor_with_matrix_approach(unique_origins, unique_destinations)
                roads_analysis = self._analyze_matrix_response(api_response, roads_list, unique_origins, unique_destinations)
            
            elif road_count <= self.medium_scale_threshold:
                # Medium scale: Multiple matrix calls
                api_responses, api_calls_used = await self._medium_scale_monitoring(roads_list)
                roads_analysis = self._analyze_hybrid_response(api_responses, roads_list)
            
            elif road_count <= self.large_scale_threshold:
                # Large scale: Distributed batching
                api_responses, api_calls_used = await self._large_scale_monitoring(roads_list)
                roads_analysis = self._analyze_distributed_response(api_responses, roads_list)
            
            else:
                # Enterprise scale: Advanced optimization
                api_responses, api_calls_used = await self._enterprise_scale_monitoring(roads_list)
                roads_analysis = self._analyze_enterprise_response(api_responses, roads_list)
            
            # Step 3: Calculate comprehensive traffic analytics
            traffic_summary = self._calculate_traffic_summary(roads_analysis)
            worst_jams = self._identify_worst_jams(roads_analysis, top_n=min(10, road_count))
            scaling_metrics = self._calculate_scaling_metrics(
                road_count, api_calls_used, strategy, time.time() - start_time
            )
            
            execution_time = time.time() - start_time
            
            # Step 4: Build comprehensive response with scaling insights
            result = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "monitoring_session_id": monitoring_session_id,
                "total_roads": road_count,
                "jammed_roads": sum(1 for road in roads_analysis if road["is_jammed"]),
                "api_calls_used": api_calls_used,
                "scaling_strategy": strategy,
                "execution_time_seconds": round(execution_time, 2),
                "traffic_summary": traffic_summary,
                "roads_analysis": roads_analysis,
                "worst_jams": worst_jams,
                "scaling_metrics": scaling_metrics,
                "performance_insights": self._generate_performance_insights(scaling_metrics)
            }
            
            logger.info(f"✅ Scalable traffic monitoring completed successfully:")
            logger.info(f"   • Roads monitored: {result['total_roads']}")
            logger.info(f"   • Jammed roads: {result['jammed_roads']}")
            logger.info(f"   • API calls used: {result['api_calls_used']}")
            logger.info(f"   • Scaling strategy: {strategy['name']}")
            logger.info(f"   • Execution time: {result['execution_time_seconds']}s")
            logger.info(f"   • Records saved: {len([r for r in roads_analysis if r['confidence_score'] > 0])}/{len(roads_analysis)}")
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Scalable traffic monitoring failed: {str(e)}"
            logger.error(error_msg)
            
            return {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "monitoring_session_id": monitoring_session_id,
                "total_roads": road_count,
                "jammed_roads": 0,
                "api_calls_used": 0,
                "scaling_strategy": {"type": "error", "name": "Error Recovery"},
                "execution_time_seconds": round(execution_time, 2),
                "error": error_msg,
                "traffic_summary": {"ERROR": road_count},
                "roads_analysis": [],
                "worst_jams": [],
                "scaling_metrics": {"error": True},
                "performance_insights": ["System encountered an error during processing"]
            }

    def _select_scaling_strategy(self, road_count: int) -> Dict[str, Any]:
        """Select optimal scaling strategy based on road count and constraints."""
        
        if road_count <= self.small_scale_threshold:
            return {
                "type": "small_scale",
                "name": f"Optimized Matrix Strategy",
                "description": f"Single matrix call for {road_count} roads",
                "estimated_api_calls": 1,
                "estimated_time_seconds": 1
            }
        
        elif road_count <= self.medium_scale_threshold:
            estimated_matrices = math.ceil(road_count / 25)
            return {
                "type": "medium_scale", 
                "name": f"Multi-Matrix Strategy",
                "description": f"{estimated_matrices} optimized matrix calls for {road_count} roads",
                "estimated_api_calls": estimated_matrices,
                "estimated_time_seconds": estimated_matrices * 1.5
            }
        
        elif road_count <= self.large_scale_threshold:
            estimated_batches = math.ceil(road_count / 50)
            return {
                "type": "large_scale",
                "name": f"Distributed Batch Strategy", 
                "description": f"{estimated_batches} parallel batches for {road_count} roads",
                "estimated_api_calls": road_count,
                "estimated_time_seconds": estimated_batches * 2
            }
        
        else:
            estimated_regions = min(3, math.ceil(road_count / 500))
            return {
                "type": "enterprise_scale",
                "name": f"Enterprise Multi-Region Strategy",
                "description": f"{estimated_regions} regions for {road_count} roads",
                "estimated_api_calls": road_count,
                "estimated_time_seconds": math.ceil(road_count / 100)
            }

    async def monitor_30_roads_efficiently(self, roads_list: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Monitor 30 roads for traffic jams using optimized Google Maps API calls.
        
        Args:
            roads_list: List of roads with structure:
                [{"name": "Road Name", "start": "lat,lng", "end": "lat,lng"}, ...]
        
        Returns:
            Comprehensive traffic analysis with TCI calculations and jam detection.
        """
        start_time = time.time()
        monitoring_session_id = str(uuid.uuid4())
        
        try:
            logger.info(f"Starting traffic monitoring session {monitoring_session_id} for {len(roads_list)} roads")
            
            # Step 1: Analyze unique locations for optimization strategy
            unique_origins, unique_destinations, strategy = self._analyze_locations(roads_list)
            
            # Step 2: Execute monitoring based on optimal strategy
            if strategy == "matrix":
                api_response, api_calls_used = await self._monitor_with_matrix_approach(
                    unique_origins, unique_destinations
                )
                roads_analysis = self._analyze_matrix_response(api_response, roads_list, unique_origins, unique_destinations)
            else:
                api_response, api_calls_used = await self._monitor_with_individual_approach(roads_list)
                roads_analysis = self._analyze_individual_response(api_response, roads_list)
            
            # Step 3: Calculate traffic statistics and jam detection
            traffic_summary = self._calculate_traffic_summary(roads_analysis)
            worst_jams = self._identify_worst_jams(roads_analysis)
            efficiency_metrics = self._calculate_efficiency_metrics(
                unique_origins, unique_destinations, api_calls_used, strategy
            )
            
            execution_time = time.time() - start_time
            
            # Step 4: Build comprehensive response
            result = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "monitoring_session_id": monitoring_session_id,
                "total_roads": len(roads_list),
                "jammed_roads": sum(1 for road in roads_analysis if road["is_jammed"]),
                "api_calls_used": api_calls_used,
                "processing_strategy": strategy,
                "execution_time_seconds": round(execution_time, 2),
                "traffic_summary": traffic_summary,
                "roads_analysis": roads_analysis,
                "worst_jams": worst_jams,
                "efficiency_metrics": efficiency_metrics
            }
            
            logger.info(f"Traffic monitoring completed: {result['jammed_roads']}/{result['total_roads']} roads jammed")
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Traffic monitoring failed: {str(e)}"
            logger.error(error_msg)
            
            return {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "monitoring_session_id": monitoring_session_id,
                "total_roads": len(roads_list),
                "jammed_roads": 0,
                "api_calls_used": 0,
                "processing_strategy": "error",
                "execution_time_seconds": round(execution_time, 2),
                "error": error_msg,
                "traffic_summary": {"ERROR": len(roads_list)},
                "roads_analysis": [],
                "worst_jams": [],
                "efficiency_metrics": {"error": True}
            }

    def _analyze_locations(self, roads_list: List[Dict[str, str]]) -> Tuple[List[str], List[str], str]:
        """
        Analyze road locations to determine optimal API strategy.
        
        Returns:
            Tuple of (unique_origins, unique_destinations, strategy)
        """
        origins = [road["start"] for road in roads_list]
        destinations = [road["end"] for road in roads_list]
        
        unique_origins = list(set(origins))
        unique_destinations = list(set(destinations))
        
        # Calculate matrix elements needed
        matrix_elements = len(unique_origins) * len(unique_destinations)
        
        # Choose strategy based on efficiency
        if matrix_elements <= self.max_elements_per_request and len(unique_origins) <= 25 and len(unique_destinations) <= 25:
            strategy = "matrix"
            logger.info(f"Using matrix strategy: {len(unique_origins)} origins × {len(unique_destinations)} destinations = {matrix_elements} elements")
        else:
            strategy = "individual"
            logger.info(f"Using individual strategy: Matrix would require {matrix_elements} elements (exceeds limits)")
        
        return unique_origins, unique_destinations, strategy

    async def _monitor_with_matrix_approach(self, origins: List[str], destinations: List[str]) -> Tuple[Dict, int]:
        """
        Monitor traffic using single matrix API call.
        
        Returns:
            Tuple of (api_response, api_calls_used)
        """
        try:
            # Prepare matrix request
            request_body = {
                "origins": [{"waypoint": {"location": {"latLng": self._parse_coordinates(origin)}}} for origin in origins],
                "destinations": [{"waypoint": {"location": {"latLng": self._parse_coordinates(dest)}}} for dest in destinations],
                "travelMode": "DRIVE",
                "routingPreference": "TRAFFIC_AWARE",
                "departureTime": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
            }
            
            logger.info(f"Making matrix API request: {len(origins)} origins, {len(destinations)} destinations")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.base_url,
                    headers=self.headers,
                    json=request_body
                )
                
                if response.status_code != 200:
                    raise HTTPException(
                        status_code=response.status_code,
                        detail=f"Google Maps API error: {response.text}"
                    )
                
                api_response = response.json()
                logger.info("Matrix API call successful")
                return api_response, 1
                
        except Exception as e:
            logger.error(f"Matrix API call failed: {str(e)}")
            raise

    async def _monitor_with_individual_approach(self, roads_list: List[Dict[str, str]]) -> Tuple[List[Dict], int]:
        """
        Monitor traffic using individual API calls with smart batching.
        
        Returns:
            Tuple of (api_responses_list, api_calls_used)
        """
        api_responses = []
        api_calls_used = 0
        batch_size = 10  # Process roads in batches to respect rate limits
        
        try:
            for i in range(0, len(roads_list), batch_size):
                batch = roads_list[i:i + batch_size]
                logger.info(f"Processing batch {i//batch_size + 1}: roads {i+1}-{min(i+batch_size, len(roads_list))}")
                
                batch_responses = []
                for road in batch:
                    try:
                        # Individual route request
                        request_body = {
                            "origins": [{"waypoint": {"location": {"latLng": self._parse_coordinates(road["start"])}}}],
                            "destinations": [{"waypoint": {"location": {"latLng": self._parse_coordinates(road["end"])}}}],
                            "travelMode": "DRIVE",
                            "routingPreference": "TRAFFIC_AWARE",
                            "departureTime": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
                        }
                        
                        async with httpx.AsyncClient(timeout=self.timeout) as client:
                            response = await client.post(
                                self.base_url,
                                headers=self.headers,
                                json=request_body
                            )
                            
                            if response.status_code == 200:
                                road_response = response.json()
                                road_response["road_name"] = road["name"]
                                batch_responses.append(road_response)
                                api_calls_used += 1
                            else:
                                logger.warning(f"API call failed for road {road['name']}: {response.status_code}")
                                # Create error response
                                batch_responses.append({
                                    "road_name": road["name"],
                                    "error": f"API error: {response.status_code}",
                                    "elements": []
                                })
                        
                        # Rate limiting delay
                        await asyncio.sleep(0.1)
                        
                    except Exception as e:
                        logger.warning(f"Individual API call failed for road {road['name']}: {str(e)}")
                        batch_responses.append({
                            "road_name": road["name"],
                            "error": str(e),
                            "elements": []
                        })
                
                api_responses.extend(batch_responses)
                
                # Delay between batches
                if i + batch_size < len(roads_list):
                    await asyncio.sleep(1.0)
            
            logger.info(f"Individual approach completed: {api_calls_used} API calls used")
            return api_responses, api_calls_used
            
        except Exception as e:
            logger.error(f"Individual monitoring approach failed: {str(e)}")
            raise

    def _analyze_matrix_response(self, api_response: List, roads_list: List[Dict[str, str]], 
                                origins: List[str], destinations: List[str]) -> List[Dict]:
        """
        Analyze matrix API response to calculate traffic metrics for each road.
        """
        roads_analysis = []
        # API response is a list of elements directly
        elements = api_response if isinstance(api_response, list) else api_response.get("elements", [])
        
        # Create coordinate to index mapping
        origin_map = {coord: idx for idx, coord in enumerate(origins)}
        dest_map = {coord: idx for idx, coord in enumerate(destinations)}
        
        for road_idx, road in enumerate(roads_list):
            try:
                # Find corresponding matrix element
                origin_idx = origin_map[road["start"]]
                dest_idx = dest_map[road["end"]]
                element_idx = origin_idx * len(destinations) + dest_idx
                
                if element_idx < len(elements):
                    element = elements[element_idx]
                    road_analysis = self._calculate_road_traffic_metrics(road, element, road_idx)
                else:
                    road_analysis = self._create_no_data_road_analysis(road, road_idx)
                
                roads_analysis.append(road_analysis)
                
            except Exception as e:
                logger.warning(f"Failed to analyze road {road.get('name', f'Road {road_idx}')}: {str(e)}")
                roads_analysis.append(self._create_no_data_road_analysis(road, road_idx))
        
        return roads_analysis

    def _analyze_individual_response(self, api_responses: List[Dict], roads_list: List[Dict[str, str]]) -> List[Dict]:
        """
        Analyze individual API responses to calculate traffic metrics for each road.
        """
        roads_analysis = []
        
        for road_idx, (road, api_response) in enumerate(zip(roads_list, api_responses)):
            try:
                if "error" in api_response:
                    road_analysis = self._create_no_data_road_analysis(road, road_idx)
                else:
                    # API response is a list of elements directly
                    elements = api_response if isinstance(api_response, list) else api_response.get("elements", [])
                    if elements:
                        element = elements[0]  # Single element for individual call
                        road_analysis = self._calculate_road_traffic_metrics(road, element, road_idx)
                    else:
                        road_analysis = self._create_no_data_road_analysis(road, road_idx)
                
                roads_analysis.append(road_analysis)
                
            except Exception as e:
                logger.warning(f"Failed to analyze road {road.get('name', f'Road {road_idx}')}: {str(e)}")
                roads_analysis.append(self._create_no_data_road_analysis(road, road_idx))
        
        return roads_analysis

    def _calculate_road_traffic_metrics(self, road: Dict[str, str], element: Dict, road_idx: int) -> Dict:
        """
        Calculate Traffic Congestion Index (TCI) and traffic metrics for a single road.
        
        TCI Formula: (current_duration - baseline_duration) / baseline_duration
        
        Classification Thresholds:
        - SMOOTH: TCI ≤ 0.1 (0-10% delay)
        - LIGHT: 0.1 < TCI ≤ 0.3 (10-30% delay)
        - MODERATE: 0.3 < TCI ≤ 0.6 (30-60% delay)
        - HEAVY: 0.6 < TCI ≤ 1.0 (60-100% delay)
        - SEVERE: TCI > 1.0 (>100% delay)
        """
        try:
            # Handle case where element might be a list (API response structure)
            if isinstance(element, list):
                if len(element) > 0:
                    element = element[0]  # Take first element
                else:
                    return self._create_no_data_road_analysis(road, road_idx)
            
            # Ensure element is a dictionary
            if not isinstance(element, dict):
                logger.warning(f"Unexpected element type for road {road.get('name', f'Road {road_idx}')}: {type(element)}")
                return self._create_no_data_road_analysis(road, road_idx)
            
            # Extract durations from API response
            current_duration_str = element.get("duration", "0s")
            baseline_duration_str = element.get("staticDuration", "0s")
            
            # Handle case where duration might be a dict with 'seconds' key
            if isinstance(current_duration_str, dict):
                current_duration_seconds = current_duration_str.get("seconds", 0)
            else:
                current_duration_seconds = int(str(current_duration_str).rstrip('s')) if current_duration_str else 0
            
            if isinstance(baseline_duration_str, dict):
                baseline_duration_seconds = baseline_duration_str.get("seconds", 0)
            else:
                baseline_duration_seconds = int(str(baseline_duration_str).rstrip('s')) if baseline_duration_str else 0
            
            # Convert to minutes
            current_duration_minutes = current_duration_seconds // 60
            baseline_duration_minutes = baseline_duration_seconds // 60
            
            # Calculate Traffic Congestion Index (TCI)
            if baseline_duration_seconds > 0:
                tci = (current_duration_seconds - baseline_duration_seconds) / baseline_duration_seconds
                delay_percentage = tci * 100
                delay_minutes = (current_duration_seconds - baseline_duration_seconds) // 60
            else:
                tci = 0.0
                delay_percentage = 0.0
                delay_minutes = 0
            
            # Classify traffic level based on TCI (using enum values)
            if tci <= 0.1:
                traffic_level = "SMOOTH"
            elif tci <= 0.3:
                traffic_level = "LIGHT"
            elif tci <= 0.6:
                traffic_level = "MODERATE"
            elif tci <= 1.0:
                traffic_level = "HEAVY"
            else:
                traffic_level = "SEVERE"
            
            # Traffic jam detection (TCI > 0.3 = 30%+ delay)
            is_jammed = tci > 0.3
            
            # Extract status and condition safely
            status_info = element.get("status", {})
            if isinstance(status_info, dict):
                status = status_info.get("code", "UNKNOWN")
            else:
                status = str(status_info) if status_info else "UNKNOWN"
            
            condition = element.get("condition", "UNKNOWN")
            
            road_analysis = {
                "road_name": road.get("name", f"Road {road_idx}"),
                "road_index": road_idx,
                "start_location": road["start"],
                "end_location": road["end"],
                "traffic_level": traffic_level,
                "traffic_congestion_index": round(tci, 3),
                "delay_percentage": round(delay_percentage, 1),
                "is_jammed": is_jammed,
                "current_duration_minutes": current_duration_minutes,
                "baseline_duration_minutes": baseline_duration_minutes,
                "delay_minutes": delay_minutes,
                "api_status": status,
                "traffic_condition": condition,
                "confidence_score": 1.0 if status == "OK" else 0.5
            }
            
            return road_analysis
            
        except Exception as e:
            logger.warning(f"Failed to calculate metrics for road {road.get('name', f'Road {road_idx}')}: {str(e)}")
            return self._create_no_data_road_analysis(road, road_idx)

    def _create_no_data_road_analysis(self, road: Dict[str, str], road_idx: int) -> Dict:
        """Create analysis structure for roads with no data."""
        return {
            "road_name": road.get("name", f"Road {road_idx}"),
            "road_index": road_idx,
            "start_location": road["start"],
            "end_location": road["end"],
            "traffic_level": "NO_DATA",
            "traffic_congestion_index": 0.0,
            "delay_percentage": 0.0,
            "is_jammed": False,
            "current_duration_minutes": 0,
            "baseline_duration_minutes": 0,
            "delay_minutes": 0,
            "api_status": "NO_DATA",
            "traffic_condition": "UNKNOWN",
            "confidence_score": 0.0
        }

    def _calculate_traffic_summary(self, roads_analysis: List[Dict]) -> Dict[str, int]:
        """Calculate distribution of traffic levels across all roads."""
        summary = {
            "SMOOTH": 0,
            "LIGHT": 0,
            "MODERATE": 0,
            "HEAVY": 0,
            "SEVERE": 0,
            "NO_DATA": 0
        }
        
        for road in roads_analysis:
            level = road["traffic_level"]
            if level in summary:
                summary[level] += 1
        
        return summary

    def _identify_worst_jams(self, roads_analysis: List[Dict], top_n: int = 5) -> List[Dict]:
        """Identify the worst traffic jams (highest delay percentages)."""
        # Filter jammed roads and sort by delay percentage
        jammed_roads = [road for road in roads_analysis if road["is_jammed"]]
        jammed_roads.sort(key=lambda x: x["delay_percentage"], reverse=True)
        
        # Return top N worst jams
        worst_jams = []
        for road in jammed_roads[:top_n]:
            worst_jams.append({
                "road_name": road["road_name"],
                "delay_percentage": road["delay_percentage"],
                "traffic_level": road["traffic_level"],
                "delay_minutes": road["delay_minutes"],
                "current_duration_minutes": road["current_duration_minutes"]
            })
        
        return worst_jams

    def _calculate_efficiency_metrics(self, origins: List[str], destinations: List[str], 
                                    api_calls_used: int, strategy: str) -> Dict[str, Any]:
        """Calculate API efficiency metrics."""
        unique_locations_found = len(set(origins + destinations))
        
        if strategy == "matrix":
            matrix_elements_used = len(origins) * len(destinations)
            api_efficiency_percentage = (matrix_elements_used / self.max_elements_per_request) * 100
        else:
            matrix_elements_used = api_calls_used  # Each call = 1 element for individual
            api_efficiency_percentage = (api_calls_used / 30) * 100  # Efficiency relative to road count
        
        return {
            "unique_locations_found": unique_locations_found,
            "matrix_elements_used": matrix_elements_used,
            "api_efficiency_percentage": round(api_efficiency_percentage, 1),
            "strategy_chosen": strategy,
            "api_calls_per_road": round(api_calls_used / 30, 2) if api_calls_used > 0 else 0
        }

    def _parse_coordinates(self, coord_string: str) -> Dict[str, float]:
        """Parse coordinate string 'lat,lng' to Google Maps API format."""
        try:
            lat, lng = coord_string.split(',')
            return {"latitude": float(lat.strip()), "longitude": float(lng.strip())}
        except Exception as e:
            logger.error(f"Failed to parse coordinates '{coord_string}': {str(e)}")
            raise ValueError(f"Invalid coordinate format: {coord_string}")

    async def get_route_matrix_for_traffic_jams(self, origins: List[str], destinations: List[str]) -> Dict:
        """
        Make optimized route matrix API request for traffic jam detection.
        
        Args:
            origins: List of origin coordinates in "lat,lng" format
            destinations: List of destination coordinates in "lat,lng" format
        
        Returns:
            Google Maps API response with traffic data
        """
        try:
            # Validate input limits
            if len(origins) > 25 or len(destinations) > 25:
                raise ValueError("Maximum 25 origins and 25 destinations allowed per request")
            
            elements_count = len(origins) * len(destinations)
            if elements_count > self.max_elements_per_request:
                raise ValueError(f"Request would generate {elements_count} elements, exceeding limit of {self.max_elements_per_request}")
            
            # Prepare request
            request_body = {
                "origins": [{"waypoint": {"location": {"latLng": self._parse_coordinates(origin)}}} for origin in origins],
                "destinations": [{"waypoint": {"location": {"latLng": self._parse_coordinates(dest)}}} for dest in destinations],
                "travelMode": "DRIVE",
                "routingPreference": "TRAFFIC_AWARE",
                "departureTime": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
            }
            
            logger.info(f"Making route matrix API request: {len(origins)}×{len(destinations)} = {elements_count} elements")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.base_url,
                    headers=self.headers,
                    json=request_body
                )
                
                if response.status_code != 200:
                    raise HTTPException(
                        status_code=response.status_code,
                        detail=f"Google Maps API error: {response.text}"
                    )
                
                return response.json()
                
        except Exception as e:
            logger.error(f"Route matrix API request failed: {str(e)}")
            raise

    # === SCALING METHODS ===

    async def _medium_scale_monitoring(self, roads_list: List[Dict[str, str]]) -> Tuple[List[Dict], int]:
        """Handle medium scale monitoring (31-200 roads) with optimized matrix calls."""
        logger.info(f"🔄 Medium scale: Processing {len(roads_list)} roads with hybrid strategy")
        
        # Group roads into optimal matrix batches
        road_batches = self._create_optimal_road_batches(roads_list, batch_size=25)
        
        all_responses = []
        total_api_calls = 0
        
        for batch_idx, batch in enumerate(road_batches):
            logger.info(f"   Processing batch {batch_idx + 1}/{len(road_batches)} ({len(batch)} roads)")
            
            origins = [road["start"] for road in batch]
            destinations = [road["end"] for road in batch]
            unique_origins = list(set(origins))
            unique_destinations = list(set(destinations))
            
            if len(unique_origins) <= 25 and len(unique_destinations) <= 25:
                # Use matrix approach for this batch
                response, calls = await self._monitor_with_matrix_approach(unique_origins, unique_destinations)
                all_responses.append({"type": "matrix", "data": response, "roads": batch})
                total_api_calls += calls
            else:
                # Fall back to individual approach for this batch
                response, calls = await self._monitor_with_individual_approach(batch)
                all_responses.append({"type": "individual", "data": response, "roads": batch})
                total_api_calls += calls
            
            # Rate limiting between batches
            if batch_idx < len(road_batches) - 1:
                await asyncio.sleep(1.0)
        
        return all_responses, total_api_calls

    async def _large_scale_monitoring(self, roads_list: List[Dict[str, str]]) -> Tuple[List[Dict], int]:
        """Handle large scale monitoring (200-1000 roads) with distributed batching."""
        logger.info(f"🔄 Large scale: Processing {len(roads_list)} roads with distributed strategy")
        
        # Create larger batches for parallel processing
        road_batches = self._create_optimal_road_batches(roads_list, batch_size=50)
        
        # Process batches in parallel (limited concurrency)
        semaphore = asyncio.Semaphore(5)  # Max 5 concurrent batches
        
        async def process_batch_with_semaphore(batch_idx: int, batch: List[Dict]) -> Tuple[int, Dict]:
            async with semaphore:
                logger.info(f"   🔄 Processing distributed batch {batch_idx + 1}/{len(road_batches)} ({len(batch)} roads)")
                response, calls = await self._monitor_with_individual_approach(batch)
                return batch_idx, {"type": "distributed", "data": response, "roads": batch, "api_calls": calls}
        
        # Execute all batches in parallel
        tasks = [
            process_batch_with_semaphore(idx, batch) 
            for idx, batch in enumerate(road_batches)
        ]
        
        results = await asyncio.gather(*tasks)
        
        # Sort results by batch index and calculate total API calls
        sorted_results = sorted(results, key=lambda x: x[0])
        all_responses = [result[1] for result in sorted_results]
        total_api_calls = sum(response["api_calls"] for response in all_responses)
        
        return all_responses, total_api_calls

    async def _enterprise_scale_monitoring(self, roads_list: List[Dict[str, str]]) -> Tuple[List[Dict], int]:
        """Handle enterprise scale monitoring (1000+ roads) with advanced optimization."""
        logger.info(f"🔄 Enterprise scale: Processing {len(roads_list)} roads with enterprise strategy")
        
        # Distribute roads across regions for load balancing
        road_regions = self._distribute_roads_across_regions(roads_list, num_regions=3)
        
        all_responses = []
        total_api_calls = 0
        
        # Process each region in parallel
        region_tasks = []
        for region_idx, region_roads in enumerate(road_regions):
            if region_roads:
                task = self._process_enterprise_region(region_idx, region_roads)
                region_tasks.append(task)
        
        if region_tasks:
            region_results = await asyncio.gather(*region_tasks)
            for region_response, region_calls in region_results:
                all_responses.extend(region_response)
                total_api_calls += region_calls
        
        return all_responses, total_api_calls

    async def _process_enterprise_region(self, region_idx: int, roads: List[Dict]) -> Tuple[List[Dict], int]:
        """Process a region of roads for enterprise scale monitoring."""
        logger.info(f"   🌍 Processing region {region_idx + 1} with {len(roads)} roads")
        
        # Use large scale strategy for each region
        return await self._large_scale_monitoring(roads)

    def _create_optimal_road_batches(self, roads_list: List[Dict[str, str]], batch_size: int) -> List[List[Dict]]:
        """Create optimal batches of roads for processing."""
        batches = []
        for i in range(0, len(roads_list), batch_size):
            batch = roads_list[i:i + batch_size]
            batches.append(batch)
        return batches

    def _distribute_roads_across_regions(self, roads_list: List[Dict[str, str]], num_regions: int) -> List[List[Dict]]:
        """Distribute roads across multiple regions for load balancing."""
        if not roads_list:
            return [[] for _ in range(num_regions)]
        
        region_size = math.ceil(len(roads_list) / num_regions)
        regions = []
        
        for i in range(num_regions):
            start_idx = i * region_size
            end_idx = min((i + 1) * region_size, len(roads_list))
            region_roads = roads_list[start_idx:end_idx] if start_idx < len(roads_list) else []
            regions.append(region_roads)
        
        return regions

    def _analyze_hybrid_response(self, api_responses: List[Dict], roads_list: List[Dict[str, str]]) -> List[Dict]:
        """Analyze hybrid response from multiple matrix/individual calls."""
        roads_analysis = []
        road_idx = 0
        
        for response_batch in api_responses:
            batch_roads = response_batch["roads"]
            
            if response_batch["type"] == "matrix":
                # Handle matrix response
                origins = [road["start"] for road in batch_roads]
                destinations = [road["end"] for road in batch_roads]
                unique_origins = list(set(origins))
                unique_destinations = list(set(destinations))
                
                batch_analysis = self._analyze_matrix_response(
                    response_batch["data"], batch_roads, unique_origins, unique_destinations
                )
            else:
                # Handle individual response
                batch_analysis = self._analyze_individual_response(
                    response_batch["data"], batch_roads
                )
            
            roads_analysis.extend(batch_analysis)
            road_idx += len(batch_roads)
        
        return roads_analysis

    def _analyze_distributed_response(self, api_responses: List[Dict], roads_list: List[Dict[str, str]]) -> List[Dict]:
        """Analyze distributed response from parallel batches."""
        roads_analysis = []
        
        for response_batch in api_responses:
            batch_roads = response_batch["roads"]
            batch_analysis = self._analyze_individual_response(
                response_batch["data"], batch_roads
            )
            roads_analysis.extend(batch_analysis)
        
        return roads_analysis

    def _analyze_enterprise_response(self, api_responses: List[Dict], roads_list: List[Dict[str, str]]) -> List[Dict]:
        """Analyze enterprise response from multi-region processing."""
        # Same as distributed for now, but could include caching logic
        return self._analyze_distributed_response(api_responses, roads_list)

    def _calculate_scaling_metrics(self, road_count: int, api_calls_used: int, 
                                 strategy: Dict, execution_time: float) -> Dict[str, Any]:
        """Calculate comprehensive scaling metrics."""
        
        # API efficiency metrics
        theoretical_min_calls = math.ceil(road_count / 25) if road_count > 25 else 1
        api_efficiency = (theoretical_min_calls / api_calls_used * 100) if api_calls_used > 0 else 0
        
        # Performance metrics
        roads_per_second = road_count / execution_time if execution_time > 0 else 0
        avg_time_per_road = execution_time / road_count if road_count > 0 else 0
        
        # Cost estimation (approximate)
        cost_per_call = 0.005  # $5 per 1000 calls (example)
        estimated_cost = api_calls_used * cost_per_call
        
        # Scaling score (0-100)
        scaling_score = min(100, (roads_per_second * 10) + (api_efficiency / 2))
        
        return {
            "road_count": road_count,
            "api_calls_used": api_calls_used,
            "theoretical_min_calls": theoretical_min_calls,
            "api_efficiency_percentage": round(api_efficiency, 1),
            "execution_time_seconds": round(execution_time, 2),
            "roads_per_second": round(roads_per_second, 1),
            "avg_time_per_road_ms": round(avg_time_per_road * 1000, 1),
            "estimated_cost_usd": round(estimated_cost, 4),
            "scaling_score": round(scaling_score, 1),
            "strategy_type": strategy["type"],
            "strategy_name": strategy["name"]
        }

    def _generate_performance_insights(self, metrics: Dict[str, Any]) -> List[str]:
        """Generate actionable performance insights."""
        insights = []
        
        # API efficiency insights
        if metrics["api_efficiency_percentage"] > 80:
            insights.append("🎯 Excellent API efficiency - optimal strategy selected")
        elif metrics["api_efficiency_percentage"] > 60:
            insights.append("✅ Good API efficiency - consider geographic clustering for improvement")
        else:
            insights.append("⚠️ API efficiency could be improved - consider caching or batching optimization")
        
        # Performance insights
        if metrics["roads_per_second"] > 50:
            insights.append("🚀 High throughput performance - system scales well")
        elif metrics["roads_per_second"] > 20:
            insights.append("✅ Good performance - suitable for real-time monitoring")
        else:
            insights.append("⚠️ Consider parallel processing or caching for better performance")
        
        # Cost insights
        if metrics["estimated_cost_usd"] > 1.0:
            insights.append(f"💰 High API cost (${metrics['estimated_cost_usd']:.2f}) - consider caching strategy")
        elif metrics["estimated_cost_usd"] > 0.1:
            insights.append(f"💡 Moderate cost (${metrics['estimated_cost_usd']:.2f}) - monitor usage")
        else:
            insights.append(f"💚 Low cost (${metrics['estimated_cost_usd']:.2f}) - efficient usage")
        
        # Scaling insights
        if metrics["road_count"] > 1000:
            insights.append("🏢 Enterprise scale detected - consider multi-region deployment")
        elif metrics["road_count"] > 200:
            insights.append("📈 Large scale operation - distributed processing recommended")
        
        return insights


# Sample roads data for testing (30 roads in Amman)
SAMPLE_AMMAN_ROADS = [
    {"name": "Amman-Zarqa Highway", "start": "31.9539,35.9106", "end": "32.0569,35.8469"},
    {"name": "Amman-Irbid Highway", "start": "31.9539,35.9106", "end": "32.3544,36.2384"},
    {"name": "King Abdullah II Street", "start": "31.9500,35.9200", "end": "31.9700,35.9400"},
    {"name": "Mecca Street", "start": "31.9200,35.8900", "end": "31.9800,35.9300"},
    {"name": "Queen Noor Street", "start": "31.9300,35.9100", "end": "31.9600,35.9300"},
    {"name": "Gardens Street", "start": "31.9400,35.9000", "end": "31.9700,35.9200"},
    {"name": "Rainbow Street", "start": "31.9450,35.9280", "end": "31.9500,35.9320"},
    {"name": "King Hussein Street", "start": "31.9100,35.9000", "end": "31.9500,35.9200"},
    {"name": "Zahran Street", "start": "31.9400,35.9100", "end": "31.9600,35.9300"},
    {"name": "Queen Rania Street", "start": "31.9200,35.9200", "end": "31.9500,35.9400"},
    {"name": "Prince Hassan Street", "start": "31.9300,35.9000", "end": "31.9600,35.9100"},
    {"name": "Abdoun Bridge", "start": "31.9400,35.9200", "end": "31.9450,35.9250"},
    {"name": "4th Circle - 7th Circle", "start": "31.9300,35.9100", "end": "31.9500,35.9200"},
    {"name": "Airport Highway", "start": "31.9000,35.9700", "end": "31.7200,35.9900"},
    {"name": "Desert Highway", "start": "31.8500,35.9500", "end": "31.5000,35.8000"},
    {"name": "Amman-Madaba Road", "start": "31.9000,35.9000", "end": "31.7200,35.7900"},
    {"name": "Sweileh Main Street", "start": "32.0200,35.8700", "end": "32.0400,35.8900"},
    {"name": "Jubeiha Main Road", "start": "32.0100,35.8600", "end": "32.0300,35.8800"},
    {"name": "Khalda Main Street", "start": "31.9800,35.8500", "end": "32.0000,35.8700"},
    {"name": "Marj Al-Hamam Road", "start": "31.8700,35.8500", "end": "31.9000,35.8800"},
    {"name": "Naour Main Road", "start": "31.8800,35.8200", "end": "31.9100,35.8500"},
    {"name": "Wadi Al-Seer Road", "start": "31.9200,35.8000", "end": "31.9500,35.8300"},
    {"name": "Tla Al-Ali Main Street", "start": "32.0000,35.8800", "end": "32.0200,35.9000"},
    {"name": "Shmaisani Main Street", "start": "31.9500,35.9100", "end": "31.9700,35.9300"},
    {"name": "Jabal Amman Road", "start": "31.9400,35.9200", "end": "31.9600,35.9400"},
    {"name": "Ras Al-Ain Street", "start": "31.9600,35.9300", "end": "31.9800,35.9500"},
    {"name": "Al-Hashemi Street", "start": "31.9100,35.9300", "end": "31.9300,35.9500"},
    {"name": "King Faisal Street", "start": "31.9200,35.9400", "end": "31.9400,35.9600"},
    {"name": "Prince Mohammad Street", "start": "31.9000,35.9200", "end": "31.9200,35.9400"},
    {"name": "Jordan University Street", "start": "32.0100,35.8700", "end": "32.0300,35.8900"}
]


# Global instance for use across the application
traffic_monitor = TrafficMonitoringAPI()


async def analyze_traffic_jams(api_response: Dict, roads_mapping: List) -> Dict:
    """
    Analyze API response to identify traffic jams and calculate metrics.
    
    This is a convenience function that wraps the class methods for backward compatibility.
    """
    return traffic_monitor._analyze_matrix_response(api_response, roads_mapping, [], [])


async def get_route_matrix_for_traffic_jams(origins: List[str], destinations: List[str]) -> Dict:
    """
    Make optimized API request for traffic jam detection.
    
    This is a convenience function that wraps the class method for backward compatibility.
    """
    return await traffic_monitor.get_route_matrix_for_traffic_jams(origins, destinations)