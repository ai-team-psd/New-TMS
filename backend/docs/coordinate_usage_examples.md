# Using Coordinate Pairs with Google Routes API

## Overview

The Google Routes API integration now fully supports **coordinate pairs** in the format `latitude,longitude`. This is perfect for precise location-based routing in traffic management systems.

## 🎯 **Your Coordinate Example**

Based on your coordinates:
- **Start Location**: `31.979834975709927,35.91793852981888`
- **End Location**: `31.97364941276198,35.910315749951145`

These appear to be locations in **Jordan** (based on the latitude/longitude ranges).

## 📋 **API Usage Examples**

### **1. Single Route Matrix with Your Coordinates**

```bash
curl -X POST "http://localhost:8000/api/v1/roads/route-matrix" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "origins": ["31.979834975709927,35.91793852981888"],
    "destinations": ["31.97364941276198,35.910315749951145"],
    "travel_mode": "DRIVE",
    "routing_preference": "TRAFFIC_AWARE_OPTIMAL",
    "language_code": "ar",
    "units": "METRIC"
  }'
```

**Expected Response:**
```json
{
  "matrix_results": [
    {
      "origin_index": 0,
      "destination_index": 0,
      "origin_address": "(31.979835, 35.917939)",
      "destination_address": "(31.973649, 35.910316)",
      "origin_coordinates": "31.979834975709927,35.91793852981888",
      "destination_coordinates": "31.97364941276198,35.910315749951145",
      "distance": {
        "meters": 1250,
        "text": "1.2 km"
      },
      "duration": {
        "seconds": 180,
        "text": "3 min"
      },
      "duration_in_traffic": {
        "seconds": 210,
        "text": "3 min"
      },
      "condition": "OK",
      "polyline": "encoded_polyline_data"
    }
  ],
  "request_info": {
    "origins_count": 1,
    "destinations_count": 1,
    "location_type": "coordinates",
    "language": "ar"
  }
}
```

### **2. Bulk Status Update for All Roads with Coordinates**

```bash
curl -X POST "http://localhost:8000/api/v1/roads/bulk-status-update" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "max_roads": 100,
    "batch_size": 25,
    "update_database": true,
    "include_history": true
  }'
```

**Expected Response:**
```json
{
  "total_roads_processed": 85,
  "successful_updates": 82,
  "failed_updates": 3,
  "api_calls_made": 8,
  "processing_time_seconds": 45.2,
  "updated_roads": [
    {
      "road_id": "123e4567-e89b-12d3-a456-426614174000",
      "road_name": "شارع الأردن الرئيسي",
      "old_duration": "3 min",
      "new_duration": "4 min",
      "old_distance": "1.2 km",
      "new_distance": "1.2 km",
      "traffic_duration": "5 min",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ],
  "summary": {
    "success_rate": 96.5,
    "api_efficiency": 10.6,
    "location_type": "coordinates"
  }
}
```

### **3. Preview Roads with Coordinates**

```bash
curl -X GET "http://localhost:8000/api/v1/roads/route-matrix/preview?limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Expected Response:**
```json
{
  "total_roads_in_db": 150,
  "preview_count": 10,
  "roads": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "road_name": "شارع الأردن الرئيسي",
      "start_location": "31.979834975709927,35.91793852981888",
      "end_location": "31.97364941276198,35.910315749951145",
      "last_updated": "2024-01-15T10:30:00Z"
    }
  ],
  "unique_origins": 8,
  "unique_destinations": 9,
  "estimated_api_calls": 72
}
```

## 🔧 **Python Integration Example**

### **Using with Python Requests**

```python
import requests
import json

# Your coordinates
start_coord = "31.979834975709927,35.91793852981888"
end_coord = "31.97364941276198,35.910315749951145"

# API configuration
API_BASE = "http://localhost:8000/api/v1"
TOKEN = "your_jwt_token_here"

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

def get_route_data(start_coords, end_coords):
    """Get route data for coordinate pairs."""
    
    payload = {
        "origins": [start_coords],
        "destinations": [end_coords],
        "travel_mode": "DRIVE",
        "routing_preference": "TRAFFIC_AWARE_OPTIMAL",
        "language_code": "ar"
    }
    
    response = requests.post(
        f"{API_BASE}/roads/route-matrix",
        headers=headers,
        json=payload
    )
    
    if response.status_code == 200:
        data = response.json()
        route_info = data["matrix_results"][0]
        
        print(f"Distance: {route_info['distance']['text']}")
        print(f"Duration: {route_info['duration']['text']}")
        print(f"Traffic Duration: {route_info['duration_in_traffic']['text']}")
        print(f"Condition: {route_info['condition']}")
        
        return data
    else:
        print(f"Error: {response.status_code} - {response.text}")
        return None

# Test with your coordinates
result = get_route_data(start_coord, end_coord)
```

### **Bulk Update All Roads**

```python
def bulk_update_all_roads():
    """Update all roads in the system."""
    
    payload = {
        "max_roads": 100,
        "batch_size": 25,
        "update_database": True,
        "include_history": True
    }
    
    response = requests.post(
        f"{API_BASE}/roads/bulk-status-update",
        headers=headers,
        json=payload
    )
    
    if response.status_code == 200:
        data = response.json()
        
        print(f"Total Roads Processed: {data['total_roads_processed']}")
        print(f"Successful Updates: {data['successful_updates']}")
        print(f"Failed Updates: {data['failed_updates']}")
        print(f"API Calls Made: {data['api_calls_made']}")
        print(f"Processing Time: {data['processing_time_seconds']}s")
        print(f"Success Rate: {data['summary']['success_rate']}%")
        print(f"API Efficiency: {data['summary']['api_efficiency']} roads/call")
        
        return data
    else:
        print(f"Error: {response.status_code} - {response.text}")
        return None

# Update all roads
bulk_result = bulk_update_all_roads()
```

## 🗺️ **Coordinate Format Details**

### **Supported Formats**

✅ **Supported:**
- `"31.979834975709927,35.91793852981888"` (Your format)
- `"31.9798,35.9179"` (Shorter precision)
- `"31.979834975709927, 35.91793852981888"` (With space)

❌ **Not Supported as Coordinates:**
- `"31.979834975709927"` (Missing longitude)
- `"latitude: 31.979, longitude: 35.917"` (Wrong format)
- `"31°58'47.4\"N 35°55'04.6\"E"` (DMS format)

### **Coordinate Validation**

The system automatically detects coordinate format:

```python
def is_coordinate_format(location: str) -> bool:
    """Check if location string is in coordinate format."""
    if ',' not in location:
        return False
    
    try:
        parts = location.split(',')
        if len(parts) != 2:
            return False
        
        lat = float(parts[0].strip())
        lng = float(parts[1].strip())
        
        # Basic validation for Earth coordinates
        return -90 <= lat <= 90 and -180 <= lng <= 180
    except ValueError:
        return False

# Examples
print(is_coordinate_format("31.979834975709927,35.91793852981888"))  # True
print(is_coordinate_format("عمان، الأردن"))  # False
```

## 📊 **Performance with Coordinates**

### **Advantages of Coordinates**

1. **Precision**: Exact location specification
2. **Performance**: No geocoding overhead
3. **Consistency**: Same location every time
4. **International**: Works regardless of language

### **Batch Processing Efficiency**

```python
# Example: Process 100 roads with coordinates
roads_with_coordinates = [
    {
        "start": "31.979834975709927,35.91793852981888",
        "end": "31.97364941276198,35.910315749951145"
    },
    {
        "start": "31.980000000000000,35.918000000000000",
        "end": "31.974000000000000,35.911000000000000"
    }
    # ... more roads
]

# Efficient batch processing
def process_coordinate_roads(roads, batch_size=25):
    """Process roads in efficient batches."""
    
    for i in range(0, len(roads), batch_size):
        batch = roads[i:i + batch_size]
        
        origins = [road["start"] for road in batch]
        destinations = [road["end"] for road in batch]
        
        # Single API call for entire batch
        result = get_route_matrix_data(origins, destinations)
        
        # Process results
        for j, road in enumerate(batch):
            route_info = result["matrix_results"][j]
            print(f"Road {i+j}: {route_info['distance']['text']} in {route_info['duration']['text']}")

# Process all roads efficiently
process_coordinate_roads(roads_with_coordinates)
```

## 🚀 **Best Practices for Coordinates**

### **1. Coordinate Precision**

```python
# Good: Reasonable precision for routing
"31.979835,35.917939"  # ~1 meter accuracy

# Excessive: Too much precision
"31.979834975709927123456789,35.91793852981888123456789"

# Insufficient: Too little precision
"31.98,35.92"  # ~1 km accuracy
```

### **2. Validation Before API Calls**

```python
def validate_coordinates(lat_lng_string):
    """Validate coordinate string before API call."""
    try:
        lat, lng = lat_lng_string.split(',')
        lat, lng = float(lat.strip()), float(lng.strip())
        
        # Jordan coordinate ranges (approximate)
        if not (29.0 <= lat <= 34.0):
            raise ValueError(f"Latitude {lat} outside Jordan range")
        if not (34.0 <= lng <= 40.0):
            raise ValueError(f"Longitude {lng} outside Jordan range")
            
        return True
    except Exception as e:
        print(f"Invalid coordinates: {e}")
        return False

# Validate your coordinates
start_valid = validate_coordinates("31.979834975709927,35.91793852981888")
end_valid = validate_coordinates("31.97364941276198,35.910315749951145")
```

### **3. Error Handling**

```python
def safe_coordinate_request(origins, destinations):
    """Make coordinate-based request with error handling."""
    
    try:
        # Validate all coordinates first
        for coord in origins + destinations:
            if not validate_coordinates(coord):
                raise ValueError(f"Invalid coordinate: {coord}")
        
        # Make API request
        result = get_route_matrix_data(origins, destinations)
        
        # Check for API errors
        for route in result["matrix_results"]:
            if route["condition"] != "OK":
                print(f"Route error: {route['condition']}")
        
        return result
        
    except Exception as e:
        print(f"Request failed: {e}")
        return None
```

## 🔄 **Migration from Addresses to Coordinates**

If you have existing address-based roads and want to convert to coordinates:

```python
def convert_address_to_coordinates(address):
    """Convert address to coordinates using geocoding."""
    # This would use a geocoding service
    # For now, return example coordinates
    return "31.979834975709927,35.91793852981888"

def migrate_roads_to_coordinates():
    """Migrate existing roads from addresses to coordinates."""
    
    # Get all roads with address-based locations
    roads = get_all_roads()
    
    for road in roads:
        if ',' not in road.start_location:  # Not coordinates
            # Convert to coordinates
            start_coords = convert_address_to_coordinates(road.start_location)
            end_coords = convert_address_to_coordinates(road.end_location)
            
            # Update road record
            update_road(road.id, {
                "start_location": start_coords,
                "end_location": end_coords
            })
            
            print(f"Migrated road {road.id}: {road.road_name}")
```

## 📈 **Monitoring Coordinate-Based Requests**

```python
def monitor_coordinate_performance():
    """Monitor performance of coordinate-based requests."""
    
    import time
    
    start_time = time.time()
    
    # Your coordinates
    origins = ["31.979834975709927,35.91793852981888"]
    destinations = ["31.97364941276198,35.910315749951145"]
    
    result = get_route_matrix_data(origins, destinations)
    
    end_time = time.time()
    
    print(f"Request Time: {end_time - start_time:.2f}s")
    print(f"Location Type: {result['request_info']['location_type']}")
    print(f"Success: {result['matrix_results'][0]['condition'] == 'OK'}")
    
    return result

# Monitor performance
performance_data = monitor_coordinate_performance()
```

Your coordinate-based system is now fully supported and optimized! 🎯 