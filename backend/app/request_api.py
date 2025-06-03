import json
from typing import Any, Dict, List

import requests
from fastapi import HTTPException

from app.core.config import settings


def get_road_data(start: str, end: str):

    res = requests.get(f"https://maps.googleapis.com/maps/api/directions/json?origin={start}&destination={end}&mode=driving&traffic_model=optimistic&departure_time=now&language=ar&key={settings.GOOGLE_MAPS_API_KEY}")
    if res.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to get road data")
    json_data = json.loads(res.text)['routes']
    return json_data


def get_route_matrix_essentials(
    origins: List[str], 
    destinations: List[str],
    travel_mode: str = "DRIVE",
    routing_preference: str = "TRAFFIC_UNAWARE",
    departure_time: str = None,
    language_code: str = "ar",
    units: str = "METRIC"
) -> Dict[str, Any]:
    """
    Get route matrix data from Google Routes API Compute Route Matrix Essentials.
    
    Args:
        origins: List of origin addresses/coordinates (e.g., "lat,lng" or "address")
        destinations: List of destination addresses/coordinates (e.g., "lat,lng" or "address")
        travel_mode: Travel mode (DRIVE, WALK, BICYCLE, TRANSIT)
        routing_preference: Routing preference (TRAFFIC_AWARE_OPTIMAL, TRAFFIC_AWARE, TRAFFIC_UNAWARE)
        departure_time: Departure time ("now" or RFC3339 timestamp)
        language_code: Language code for response (default: "ar" for Arabic)
        units: Distance units (METRIC or IMPERIAL)
    
    Returns:
        Dict containing route matrix data with durations, distances, and traffic info
        
    Raises:
        HTTPException: If API request fails or returns error
    """
    
    def parse_location(location: str) -> Dict[str, Any]:
        """Parse location string as either coordinates or address."""
        # Check if it's coordinates (lat,lng format)
        if ',' in location and location.replace(',', '').replace('.', '').replace('-', '').isdigit():
            try:
                lat, lng = location.split(',')
                return {
                    "location": {
                        "latLng": {
                            "latitude": float(lat.strip()),
                            "longitude": float(lng.strip())
                        }
                    }
                }
            except (ValueError, IndexError):
                # Fall back to address if coordinate parsing fails
                return {"address": location}
        else:
            # Treat as address
            return {"address": location}
    
    # Prepare the request payload
    payload = {
        "origins": [{"waypoint": parse_location(origin)} for origin in origins],
        "destinations": [{"waypoint": parse_location(destination)} for destination in destinations],
        "travelMode": travel_mode,
        "routingPreference": routing_preference,
        "languageCode": language_code,
        "units": units
    }
    
    # Only add departure time if specified and for traffic-aware routing
    if departure_time and routing_preference in ["TRAFFIC_AWARE", "TRAFFIC_AWARE_OPTIMAL"]:
        if departure_time == "now":
            from datetime import datetime, timezone, timedelta
            # Add 1 minute to current time to ensure it's in the future
            future_time = datetime.now(timezone.utc) + timedelta(minutes=1)
            payload["departureTime"] = future_time.isoformat()
        else:
            payload["departureTime"] = departure_time
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": settings.GOOGLE_MAPS_API_KEY,
        "X-Goog-FieldMask": "*"
    }
    
    try:
        response = requests.post(
            "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code != 200:
            error_detail = f"Google Routes API failed with status {response.status_code}"
            try:
                error_data = response.json()
                if "error" in error_data:
                    error_detail += f": {error_data['error'].get('message', 'Unknown error')}"
                    # Log additional error details for debugging
                    if "error" in error_data and "details" in error_data["error"]:
                        error_detail += f" | Details: {error_data['error']['details']}"
            except json.JSONDecodeError:
                error_detail += f": {response.text}"
            
            # Log the full request details for debugging
            from app.core.logger import app_logger
            app_logger.error(f"🔍 Google Routes API Error Details:")
            app_logger.error(f"   • Status Code: {response.status_code}")
            app_logger.error(f"   • Request URL: https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix")
            app_logger.error(f"   • Origins count: {len(origins)}")
            app_logger.error(f"   • Destinations count: {len(destinations)}")
            app_logger.error(f"   • Travel mode: {travel_mode}")
            app_logger.error(f"   • Routing preference: {routing_preference}")
            app_logger.error(f"   • Response: {response.text[:500]}...")  # First 500 chars
            
            raise HTTPException(status_code=400, detail=error_detail)
        
        response_data = response.json()
        
        # Debug logging for successful response
        from app.core.logger import app_logger
        app_logger.info(f"🎉 Google Routes API Success:")
        app_logger.info(f"   • Response type: {type(response_data)}")
        app_logger.info(f"   • Response keys: {list(response_data.keys()) if isinstance(response_data, dict) else 'Not a dict'}")
        app_logger.info(f"   • Response preview: {str(response_data)[:500]}...")
        
        return response_data
        
    except requests.exceptions.RequestException as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to connect to Google Routes API: {str(e)}"
        )
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Invalid JSON response from Google Routes API: {str(e)}"
        )


def get_route_matrix_for_roads(
    road_start_locations: List[str],
    road_end_locations: List[str],
    include_traffic: bool = True
) -> Dict[str, Any]:
    """
    Get route matrix data specifically for road network analysis.
    
    This function is optimized for traffic management system needs,
    providing essential route data for multiple road segments.
    Supports both coordinate pairs (lat,lng) and address strings.
    
    Args:
        road_start_locations: List of starting points for roads (coordinates or addresses)
        road_end_locations: List of ending points for roads (coordinates or addresses)
        include_traffic: Whether to include traffic data in the response
        
    Returns:
        Dict containing processed route matrix data suitable for road models
        
    Raises:
        HTTPException: If API request fails
    """
    
    # Import required modules at the top to ensure they're available in all scopes
    from app.core.logger import app_logger
    import math
    import time
    
    if not road_start_locations or not road_end_locations:
        raise HTTPException(
            status_code=400, 
            detail="Both start and end locations must be provided"
        )
    
    # Check API limits based on routing preference
    max_elements = 100 if include_traffic else 625  # Traffic-aware has stricter limits
    total_elements = len(road_start_locations) * len(road_end_locations)
    
    if include_traffic and total_elements > 100:
        # For traffic-aware requests, we need to batch the requests
        app_logger.info(f"⚠️ Large request detected: {total_elements} elements > 100 limit for traffic-aware routing")
        app_logger.info(f"   Will process in batches to stay within API limits")
    elif not include_traffic and (len(road_start_locations) > 25 or len(road_end_locations) > 25):
        raise HTTPException(
            status_code=400, 
            detail="Maximum 25 origins and 25 destinations allowed per request for traffic-unaware routing"
        )
    
    # Validate location data
    app_logger.info(f"🔍 Validating locations before API call:")
    app_logger.info(f"   • Start locations: {road_start_locations}")
    app_logger.info(f"   • End locations: {road_end_locations}")
    app_logger.info(f"   • Include traffic: {include_traffic}")
    
    # Check for empty or invalid locations
    for i, location in enumerate(road_start_locations):
        if not location or not location.strip():
            raise HTTPException(
                status_code=400,
                detail=f"Start location at index {i} is empty or invalid"
            )
    
    for i, location in enumerate(road_end_locations):
        if not location or not location.strip():
            raise HTTPException(
                status_code=400,
                detail=f"End location at index {i} is empty or invalid"
            )
    
    def format_location_for_display(location: str) -> str:
        """Format location for display in results."""
        # If it's coordinates, format nicely
        if ',' in location and location.replace(',', '').replace('.', '').replace('-', '').isdigit():
            try:
                lat, lng = location.split(',')
                return f"({float(lat.strip()):.6f}, {float(lng.strip()):.6f})"
            except (ValueError, IndexError):
                return location
        return location
    
    def calculate_batch_size(origins_count: int, destinations_count: int, max_elements: int) -> tuple[int, int]:
        """Calculate optimal batch sizes to stay within API limits."""
        if origins_count * destinations_count <= max_elements:
            return origins_count, destinations_count
        
        # Try to keep batches as square as possible for efficiency
        max_batch_size = int(math.sqrt(max_elements))
        
        # Ensure we don't exceed the limits
        origins_batch = min(origins_count, max_batch_size)
        destinations_batch = min(destinations_count, max_elements // origins_batch)
        
        return origins_batch, destinations_batch

    try:
        # Choose routing preference based on whether traffic is needed
        routing_preference = "TRAFFIC_AWARE_OPTIMAL" if include_traffic else "TRAFFIC_UNAWARE"
        departure_time = "now" if include_traffic else None
        batch_count = 1  # Initialize batch count
        
        # Check if we need to batch the request
        if include_traffic and total_elements > 100:
            # Process in batches for traffic-aware requests
            origins_batch_size, destinations_batch_size = calculate_batch_size(
                len(road_start_locations), 
                len(road_end_locations), 
                100
            )
            
            app_logger.info(f"🔄 Processing in batches:")
            app_logger.info(f"   • Batch size: {origins_batch_size} × {destinations_batch_size} = {origins_batch_size * destinations_batch_size} elements")
            
            all_elements = []
            batch_count = 0
            
            # Process origins in batches
            for i in range(0, len(road_start_locations), origins_batch_size):
                origins_batch = road_start_locations[i:i + origins_batch_size]
                
                # Process destinations in batches
                for j in range(0, len(road_end_locations), destinations_batch_size):
                    destinations_batch = road_end_locations[j:j + destinations_batch_size]
                    batch_count += 1
                    
                    app_logger.info(f"📦 Processing batch {batch_count}: origins {i}-{i+len(origins_batch)-1}, destinations {j}-{j+len(destinations_batch)-1}")
                    
                    try:
                        app_logger.info(f"🔄 Calling Google Routes API for batch {batch_count}...")
                        batch_data = get_route_matrix_essentials(
                            origins=origins_batch,
                            destinations=destinations_batch,
                            routing_preference=routing_preference,
                            departure_time=departure_time
                        )
                        
                        # Adjust indices for the batch
                        if isinstance(batch_data, list):
                            batch_elements = batch_data
                        else:
                            batch_elements = batch_data.get("elements", [])
                        
                        app_logger.info(f"📊 Batch {batch_count} raw response: {len(batch_elements)} elements")
                        
                        for element in batch_elements:
                            # Adjust indices to match the original arrays
                            original_origin_idx = element.get("originIndex", 0) + i
                            original_dest_idx = element.get("destinationIndex", 0) + j
                            element["originIndex"] = original_origin_idx
                            element["destinationIndex"] = original_dest_idx
                            all_elements.append(element)
                        
                        app_logger.info(f"✅ Batch {batch_count} completed: {len(batch_elements)} elements processed")
                        
                        # Add a small delay between batches to be respectful to the API
                        if batch_count > 1:  # No delay for the first batch
                            time.sleep(0.1)  # 100ms delay between batches
                        
                    except HTTPException as he:
                        app_logger.error(f"❌ Batch {batch_count} failed with HTTP error: {he.detail}")
                        # Continue with other batches
                        continue
                    except Exception as e:
                        app_logger.error(f"❌ Batch {batch_count} failed with unexpected error: {str(e)}")
                        app_logger.error(f"   Error type: {type(e).__name__}")
                        # Continue with other batches
                        continue
            
            matrix_data = all_elements
            app_logger.info(f"🎉 All batches completed: {len(all_elements)} total elements from {batch_count} batches")
            
            # Validate that we got some results
            if len(all_elements) == 0:
                app_logger.warning(f"⚠️ No elements returned from any batch - all {batch_count} batches failed")
            else:
                success_rate = (len(all_elements) / total_elements) * 100
                app_logger.info(f"📊 Batch success rate: {success_rate:.1f}% ({len(all_elements)}/{total_elements} elements)")
            
        else:
            # Single request for smaller datasets or traffic-unaware requests
            matrix_data = get_route_matrix_essentials(
                origins=road_start_locations,
                destinations=road_end_locations,
                routing_preference=routing_preference,
                departure_time=departure_time
            )
        
        # Process and structure the data for road models
        processed_data = {
            "matrix_results": [],
            "request_info": {
                "origins_count": len(road_start_locations),
                "destinations_count": len(road_end_locations),
                "total_elements": total_elements,
                "timestamp": None,
                "language": "ar",
                "location_type": "coordinates" if any(',' in loc for loc in road_start_locations) else "addresses",
                "traffic_included": include_traffic,
                "routing_preference": routing_preference,
                "batched": include_traffic and total_elements > 100,
                "batch_count": batch_count if include_traffic and total_elements > 100 else 1
            }
        }
        
        # The response is a list of route elements, not a dict with "elements" key
        if isinstance(matrix_data, list):
            elements = matrix_data
        else:
            # Fallback for different response format
            elements = matrix_data.get("elements", [])
        
        # Create a mapping from (originIndex, destinationIndex) to element
        element_map = {}
        for element in elements:
            origin_idx = element.get("originIndex", 0)
            dest_idx = element.get("destinationIndex", 0)
            element_map[(origin_idx, dest_idx)] = element
        
        # Process each origin-destination pair
        for i, origin in enumerate(road_start_locations):
            for j, destination in enumerate(road_end_locations):
                route_info = {
                    "origin_index": i,
                    "destination_index": j,
                    "origin_address": format_location_for_display(origin),
                    "destination_address": format_location_for_display(destination),
                    "origin_coordinates": origin if ',' in origin else None,
                    "destination_coordinates": destination if ',' in destination else None,
                    "distance": None,
                    "duration": None,  # Traffic-free baseline duration
                    "duration_in_traffic": None,  # Current duration with traffic
                    "traffic_delay": None,  # Difference between traffic and baseline
                    "condition": "NOT_FOUND",
                    "polyline": None
                }
                
                # Find the corresponding element in the response
                element = element_map.get((i, j))
                
                if element:
                    # Extract condition
                    route_info["condition"] = element.get("condition", "UNKNOWN")
                    
                    if element.get("condition") == "ROUTE_EXISTS":
                        # Extract distance information
                        if "distanceMeters" in element:
                            distance_meters = element["distanceMeters"]
                            route_info["distance"] = {
                                "meters": distance_meters,
                                "text": f"{distance_meters / 1000:.1f} km"
                            }
                            
                            # Use localized text if available
                            if "localizedValues" in element and "distance" in element["localizedValues"]:
                                route_info["distance"]["text"] = element["localizedValues"]["distance"]["text"]
                        
                        # Extract baseline duration (without traffic)
                        baseline_seconds = None
                        if "staticDuration" in element:
                            baseline_seconds = int(element["staticDuration"].rstrip('s'))
                            route_info["duration"] = {
                                "seconds": baseline_seconds,
                                "text": f"{baseline_seconds // 60} min" if baseline_seconds >= 60 else f"{baseline_seconds} sec"
                            }
                            
                            # Use localized text if available
                            if "localizedValues" in element and "staticDuration" in element["localizedValues"]:
                                route_info["duration"]["text"] = element["localizedValues"]["staticDuration"]["text"]
                        
                        # Extract current duration (with traffic if available)
                        current_seconds = None
                        if "duration" in element:
                            current_seconds = int(element["duration"].rstrip('s'))
                            route_info["duration_in_traffic"] = {
                                "seconds": current_seconds,
                                "text": f"{current_seconds // 60} min" if current_seconds >= 60 else f"{current_seconds} sec"
                            }
                            
                            # Use localized text if available
                            if "localizedValues" in element and "duration" in element["localizedValues"]:
                                route_info["duration_in_traffic"]["text"] = element["localizedValues"]["duration"]["text"]
                        
                        # Calculate traffic delay if both durations are available
                        if baseline_seconds is not None and current_seconds is not None:
                            delay_seconds = current_seconds - baseline_seconds
                            route_info["traffic_delay"] = {
                                "seconds": delay_seconds,
                                "text": f"+{delay_seconds // 60} min" if delay_seconds >= 60 else f"+{delay_seconds} sec",
                                "percentage": round((delay_seconds / baseline_seconds) * 100, 1) if baseline_seconds > 0 else 0
                            }
                            
                            # Log traffic comparison for debugging
                            app_logger.info(f"🚦 Traffic Analysis for route {i}->{j}:")
                            app_logger.info(f"   • Baseline: {baseline_seconds}s")
                            app_logger.info(f"   • With traffic: {current_seconds}s")
                            app_logger.info(f"   • Delay: {delay_seconds}s ({route_info['traffic_delay']['percentage']}%)")
                        
                        # If only one duration is available, use it for both
                        elif current_seconds is not None and baseline_seconds is None:
                            # Only traffic-aware duration available
                            route_info["duration"] = route_info["duration_in_traffic"].copy()
                        elif baseline_seconds is not None and current_seconds is None:
                            # Only baseline duration available
                            route_info["duration_in_traffic"] = route_info["duration"].copy()
                        
                        # Extract polyline if available
                        if "polyline" in element and "encodedPolyline" in element["polyline"]:
                            route_info["polyline"] = element["polyline"]["encodedPolyline"]
                
                processed_data["matrix_results"].append(route_info)
        
        return processed_data
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing route matrix data: {str(e)}"
        )
