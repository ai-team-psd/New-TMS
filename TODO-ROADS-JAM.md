# AI Agent Prompt: Implement 30-Road Traffic Monitoring System

## Project Overview
I need you to implement a comprehensive traffic monitoring system that efficiently monitors 30 roads for traffic jams using Google Maps Routes API while staying within the free Pro tier limits (5,000 calls/month).

## Technical Requirements

### API Configuration
- **Endpoint**: `https://routes.googleapis.com/directions/v2:computeRouteMatrix`
- **Routing Preference**: `TRAFFIC_AWARE` (NOT `TRAFFIC_AWARE_OPTIMAL`)
- **Field Mask**: `"originIndex,destinationIndex,duration,staticDuration,status,condition"`
- **Element Limit**: Maximum 625 elements per request for `TRAFFIC_AWARE`
- **Traffic Model**: `BEST_GUESS`
- **Departure Time**: Always set to current time + 1 minute (required for traffic data)

### Traffic Jam Detection Algorithm
```python
# Traffic Congestion Index (TCI) Formula
TCI = (current_duration - baseline_duration) / baseline_duration

# Classification Thresholds
- SMOOTH: TCI ≤ 0.1 (0-10% delay)
- LIGHT: 0.1 < TCI ≤ 0.3 (10-30% delay)  
- MODERATE: 0.3 < TCI ≤ 0.6 (30-60% delay)
- HEAVY: 0.6 < TCI ≤ 1.0 (60-100% delay)
- SEVERE: TCI > 1.0 (>100% delay)

# Traffic Jam Threshold: TCI > 0.3 (30%+ delay)
```

### Optimization Strategy
1. **Matrix Approach**: Extract unique locations from 30 roads and use single API call if ≤25 unique locations
2. **Individual Approach**: If too many unique locations, monitor roads individually with batching
3. **Smart Batching**: Process requests in batches to respect API limits
4. **Efficient Caching**: Cache results for 10-15 minutes during peak hours

## Implementation Requirements

### Core Functions Needed

#### 1. Main Monitoring Function
```python
def monitor_30_roads_efficiently(roads_list: List[Dict[str, str]]) -> Dict[str, Any]:
    """
    Input: List of 30 roads with structure:
    [
        {"name": "Road Name", "start": "lat,lng", "end": "lat,lng"},
        ...
    ]
    
    Output: Comprehensive traffic analysis with:
    - Total jammed roads count
    - Traffic level distribution
    - Worst jams list
    - API calls used
    - Individual road analysis
    """
```

#### 2. Traffic Analysis Function
```python
def analyze_traffic_jams(api_response: Dict, roads_mapping: List) -> Dict:
    """
    Process API response to identify:
    - Traffic Congestion Index for each road
    - Traffic level classification
    - Jam detection (>30% delay)
    - Statistical summaries
    """
```

#### 3. API Request Function
```python
def get_route_matrix_for_traffic_jams(origins: List[str], destinations: List[str]) -> Dict:
    """
    Make optimized API request with:
    - Correct endpoint and headers
    - Minimal field mask for cost efficiency
    - Proper error handling
    - Traffic-aware routing configuration
    """
```

### Error Handling Requirements
- Graceful handling of API rate limits
- Fallback strategies for failed requests
- Comprehensive logging for debugging
- Proper HTTP status code handling
- Timeout management (30 seconds)

### Performance Optimization
- **Field Masking**: Only request essential fields to reduce costs
- **Batching Logic**: Automatically batch large requests
- **Location Deduplication**: Use unique locations to minimize API calls
- **Rate Limiting**: Add small delays between batch requests
- **Response Caching**: Implement intelligent caching strategy

### Output Format Requirements

#### Success Response Structure
```json
{
  "timestamp": "2025-06-07T14:30:00Z",
  "total_roads": 30,
  "jammed_roads": 8,
  "api_calls_used": 1,
  "processing_strategy": "matrix", // or "individual"
  "traffic_summary": {
    "SMOOTH": 15,
    "LIGHT": 7,
    "MODERATE": 5, 
    "HEAVY": 2,
    "SEVERE": 1,
    "NO_DATA": 0
  },
  "roads_analysis": [
    {
      "road_name": "Highway 1",
      "road_index": 0,
      "start_location": "31.9539,35.9106",
      "end_location": "32.0569,35.8469",
      "traffic_level": "MODERATE",
      "delay_percentage": 45.2,
      "is_jammed": true,
      "current_duration_min": 25,
      "baseline_duration_min": 17,
      "delay_minutes": 8
    }
  ],
  "worst_jams": [
    {
      "road_name": "Highway 5",
      "delay_percentage": 85.3,
      "traffic_level": "SEVERE",
      "delay_minutes": 15
    }
  ],
  "efficiency_metrics": {
    "unique_locations_found": 18,
    "matrix_elements_used": 324,
    "api_efficiency_percentage": 52.0
  }
}
```

### Environment Configuration
```python
# Required environment variables
GOOGLE_MAPS_API_KEY = "your_api_key_here"

# Required imports
import requests
import json
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
import math
import time
```

### Usage Monitoring Requirements
- Track API calls per day/month
- Calculate free tier usage percentage
- Warn when approaching limits
- Provide cost estimates for scaling

### Sample 30 Roads Data Structure
```python
sample_roads = [
    {"name": "Amman-Zarqa Highway", "start": "31.9539,35.9106", "end": "32.0569,35.8469"},
    {"name": "Amman-Irbid Highway", "start": "31.9539,35.9106", "end": "32.3544,36.2384"},
    {"name": "King Abdullah II St", "start": "31.9500,35.9200", "end": "31.9700,35.9400"},
    # ... 27 more roads
]
```

## Quality Requirements

### Code Quality
- Clean, readable Python code with proper type hints
- Comprehensive docstrings for all functions
- Proper exception handling with meaningful error messages
- Logging for debugging and monitoring
- Modular design for easy maintenance

### Performance Requirements
- **Response Time**: Complete analysis within 30 seconds
- **API Efficiency**: Minimize API calls through smart batching
- **Memory Usage**: Efficient data structures for large datasets
- **Error Recovery**: Graceful degradation when some roads fail

### Testing Requirements
- Unit tests for traffic analysis functions
- Integration tests for API interactions
- Mock API responses for testing
- Edge case handling (no traffic data, API failures)

## Deployment Considerations

### Scheduling Integration
```python
def schedule_traffic_monitoring():
    """
    Integration points for cron jobs or task schedulers:
    - Peak hours: Every 10-15 minutes
    - Regular hours: Every 30 minutes  
    - Off-peak: Every hour
    """
```

### Database Integration
```python
def save_traffic_results(results: Dict[str, Any]):
    """
    Save results to database for:
    - Historical analysis
    - Trend detection
    - Dashboard visualization
    """
```

### API Key Management
- Secure API key storage
- Environment variable configuration
- Key rotation support
- Usage monitoring

## Success Criteria

1. **Functionality**: Successfully monitors all 30 roads and detects traffic jams
2. **Efficiency**: Uses ≤240 API calls per month (4.8% of free tier)
3. **Accuracy**: Correctly calculates Traffic Congestion Index and classifications
4. **Reliability**: Handles API failures gracefully with proper error recovery
5. **Performance**: Completes full analysis within 30 seconds
6. **Maintainability**: Clean, documented code ready for production use

## Additional Context

This system will be used for:
- Real-time traffic monitoring dashboard
- Automated alerts for severe traffic jams
- Historical traffic pattern analysis
- Route optimization recommendations

The implementation should be production-ready with proper error handling, logging, and monitoring capabilities. Focus on efficiency and staying within the Google Maps API free tier limits while providing comprehensive traffic jam detection.

Please implement this system following all requirements and best practices. Include example usage and testing scenarios.