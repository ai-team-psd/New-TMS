# Google Routes API Integration Guide

This document explains the integration of Google Routes API Compute Route Matrix Essentials in the Traffic Management System (TMS) for enhanced road data processing and analysis.

## Overview

The Google Routes API integration provides advanced route computation capabilities including:

- **Route Matrix Computation**: Calculate distances, durations, and traffic data between multiple origin-destination pairs
- **Traffic-Aware Routing**: Real-time traffic consideration for optimal route planning
- **Batch Processing**: Efficient processing of multiple roads simultaneously
- **Arabic Language Support**: Full support for Arabic addresses and responses

## API Endpoints

### 1. Compute Route Matrix
**Endpoint**: `POST /api/v1/roads/route-matrix`

Computes route matrix for custom origin-destination pairs.

#### Request Example:
```json
{
  "origins": [
    "عمان، الأردن",
    "إربد، الأردن"
  ],
  "destinations": [
    "البحر الميت، الأردن",
    "العقبة، الأردن"
  ],
  "travel_mode": "DRIVE",
  "routing_preference": "TRAFFIC_AWARE_OPTIMAL",
  "departure_time": "now",
  "language_code": "ar",
  "units": "METRIC"
}
```

#### Response Example:
```json
{
  "matrix_results": [
    {
      "origin_index": 0,
      "destination_index": 0,
      "origin_address": "عمان، الأردن",
      "destination_address": "البحر الميت، الأردن",
      "distance": {
        "meters": 55200,
        "text": "55.2 km"
      },
      "duration": {
        "seconds": 3000,
        "text": "50 min"
      },
      "duration_in_traffic": {
        "seconds": 3900,
        "text": "65 min"
      },
      "condition": "OK",
      "polyline": "encoded_polyline_data"
    }
  ],
  "request_info": {
    "origins_count": 2,
    "destinations_count": 2,
    "timestamp": "2024-01-15T10:30:00Z",
    "language": "ar"
  }
}
```

### 2. Compute Route Matrix for Roads
**Endpoint**: `POST /api/v1/roads/route-matrix/roads`

Computes route matrix specifically for roads stored in the database.

#### Request Example:
```json
{
  "road_ids": [
    "550e8400-e29b-41d4-a716-446655440000",
    "550e8400-e29b-41d4-a716-446655440001"
  ],
  "max_roads": 25
}
```

#### Response includes additional road database information:
```json
{
  "matrix_results": [...],
  "request_info": {
    "origins_count": 2,
    "destinations_count": 2,
    "roads_processed": 2,
    "unique_origins": 2,
    "unique_destinations": 2,
    "road_details": [
      {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "road_name": "شارع الأردن",
        "start_location": "عمان، الأردن",
        "end_location": "إربد، الأردن"
      }
    ]
  }
}
```

### 3. Preview Route Matrix Roads
**Endpoint**: `GET /api/v1/roads/route-matrix/preview?limit=10`

Preview roads that would be processed before making actual API calls.

#### Response Example:
```json
{
  "total_roads_in_db": 150,
  "preview_count": 10,
  "roads": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "road_name": "شارع الأردن",
      "start_location": "عمان، الأردن",
      "end_location": "إربد، الأردن",
      "last_updated": "2024-01-15T08:30:00Z"
    }
  ],
  "unique_origins": 8,
  "unique_destinations": 9,
  "estimated_api_calls": 72
}
```

## Function Documentation

### Core Functions

#### `get_route_matrix_essentials()`
Core function for Google Routes API integration.

```python
def get_route_matrix_essentials(
    origins: List[str], 
    destinations: List[str],
    travel_mode: str = "DRIVE",
    routing_preference: str = "TRAFFIC_AWARE_OPTIMAL",
    departure_time: str = "now",
    language_code: str = "ar",
    units: str = "METRIC"
) -> Dict[str, Any]:
```

**Parameters:**
- `origins`: List of origin addresses/coordinates
- `destinations`: List of destination addresses/coordinates
- `travel_mode`: Travel mode (DRIVE, WALK, BICYCLE, TRANSIT)
- `routing_preference`: Routing preference (TRAFFIC_AWARE_OPTIMAL, TRAFFIC_AWARE, TRAFFIC_UNAWARE)
- `departure_time`: Departure time ("now" or RFC3339 timestamp)
- `language_code`: Language code for response (default: "ar" for Arabic)
- `units`: Distance units (METRIC or IMPERIAL)

#### `get_route_matrix_for_roads()`
Specialized function for road network analysis.

```python
def get_route_matrix_for_roads(
    road_start_locations: List[str],
    road_end_locations: List[str]
) -> Dict[str, Any]:
```

**Features:**
- Input validation (maximum 25 origins/destinations)
- Automatic deduplication of locations
- Structured response optimized for road models
- Arabic language support
- Traffic-aware routing by default

## Configuration

### API Key Configuration
The Google Maps API key is configured in `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # Google Maps API Configuration
    GOOGLE_MAPS_API_KEY: str = "your_api_key_here"
```

### Environment Variables
Add your Google Maps API key to the `.env` file:

```bash
GOOGLE_MAPS_API_KEY=your_actual_api_key_here
```

## Usage Examples

### Python Usage

```python
from app.request_api import get_route_matrix_essentials, get_route_matrix_for_roads

# Basic route matrix computation
origins = ["عمان، الأردن", "إربد، الأردن"]
destinations = ["البحر الميت، الأردن", "العقبة، الأردن"]

matrix_data = get_route_matrix_essentials(origins, destinations)

# Road-specific route matrix
road_starts = ["عمان، الأردن", "الزرقاء، الأردن"]
road_ends = ["إربد، الأردن", "البحر الميت، الأردن"]

road_matrix = get_route_matrix_for_roads(road_starts, road_ends)
```

### cURL Examples

```bash
# Compute route matrix
curl -X POST "http://localhost:8000/api/v1/roads/route-matrix" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "origins": ["عمان، الأردن"],
    "destinations": ["إربد، الأردن"],
    "travel_mode": "DRIVE",
    "routing_preference": "TRAFFIC_AWARE_OPTIMAL"
  }'

# Preview roads
curl -X GET "http://localhost:8000/api/v1/roads/route-matrix/preview?limit=5" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Compute matrix for specific roads
curl -X POST "http://localhost:8000/api/v1/roads/route-matrix/roads" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "road_ids": ["550e8400-e29b-41d4-a716-446655440000"],
    "max_roads": 10
  }'
```

## Error Handling

### Common Error Responses

#### API Key Issues
```json
{
  "detail": "Google Routes API failed with status 403: API key not valid"
}
```

#### Input Validation Errors
```json
{
  "detail": "Maximum 25 origins allowed per request"
}
```

#### Network Issues
```json
{
  "detail": "Failed to connect to Google Routes API: Connection timeout"
}
```

### Error Handling Best Practices

1. **Input Validation**: Always validate origins/destinations count before API calls
2. **Retry Logic**: Implement exponential backoff for transient failures
3. **Rate Limiting**: Respect Google Routes API rate limits
4. **Fallback**: Have fallback mechanisms for API failures

## Performance Considerations

### API Limits
- **Maximum Origins**: 25 per request
- **Maximum Destinations**: 25 per request
- **Maximum Elements**: 625 (25×25) per request
- **Rate Limits**: Follow Google Routes API quotas

### Optimization Strategies

1. **Location Deduplication**: Remove duplicate origins/destinations
2. **Batch Processing**: Group multiple roads efficiently
3. **Caching**: Cache results for frequently requested routes
4. **Async Processing**: Use background tasks for large datasets

### Sample Performance Code

```python
# Efficient batch processing
def process_roads_in_batches(roads: List[Roads], batch_size: int = 20):
    for i in range(0, len(roads), batch_size):
        batch = roads[i:i + batch_size]
        
        start_locations = list(set(road.start_location for road in batch))
        end_locations = list(set(road.end_location for road in batch))
        
        if len(start_locations) <= 25 and len(end_locations) <= 25:
            matrix_data = get_route_matrix_for_roads(start_locations, end_locations)
            # Process matrix_data
```

## Integration with TMS

### Database Updates
The route matrix data can be used to update road information:

```python
# Update roads with latest traffic data
for route_info in matrix_data["matrix_results"]:
    if route_info["condition"] == "OK":
        # Update road duration and distance
        road.duration = route_info["duration"]["text"]
        road.distance = route_info["distance"]["text"]
        road.duration_in_traffic = route_info["duration_in_traffic"]["text"]
        
        # Save to database
        session.add(road)
        session.commit()
```

### Historical Data
Store route matrix results in `HistoryRoads` for trend analysis:

```python
history_road = HistoryRoads(
    road_id=road.id,
    road_name=road.road_name,
    start_location=road.start_location,
    end_location=road.end_location,
    distance=route_info["distance"]["text"],
    duration=route_info["duration"]["text"],
    duration_in_traffic=route_info["duration_in_traffic"]["text"],
    traffic_conditions="Real-time",
    weather_conditions="Clear",
    source="Google Routes API",
    api_response=matrix_data
)
```

## Testing

### Unit Tests
Run the comprehensive test suite:

```bash
cd backend
pytest app/tests/test_api/test_route_matrix.py -v
```

### Test Coverage
- ✅ Basic API functionality
- ✅ Error handling scenarios  
- ✅ Input validation
- ✅ Arabic language support
- ✅ Traffic-aware routing
- ✅ Performance with maximum inputs
- ✅ Database integration logic

### Manual Testing
1. Test with real Arabic addresses
2. Verify traffic data accuracy during peak hours
3. Test API limits and error responses
4. Validate polyline encoding/decoding

## Security Considerations

### API Key Protection
- Store API key in environment variables
- Never commit API keys to version control
- Rotate API keys regularly
- Monitor API usage and costs

### Input Validation
- Sanitize all location inputs
- Validate coordinate formats
- Prevent injection attacks
- Limit request sizes

### Rate Limiting
- Implement application-level rate limiting
- Monitor and alert on unusual usage patterns
- Set up quota monitoring and alerts
- Implement graceful degradation

## Monitoring and Logging

### Key Metrics to Monitor
- API response times
- Success/failure rates
- API quota usage
- Error frequencies
- Traffic data accuracy

### Logging Example
```python
import logging

logger = logging.getLogger(__name__)

def get_route_matrix_with_logging(origins, destinations):
    logger.info(f"Computing route matrix for {len(origins)} origins, {len(destinations)} destinations")
    
    try:
        result = get_route_matrix_essentials(origins, destinations)
        logger.info(f"Route matrix computed successfully, {len(result['elements'])} elements")
        return result
    except Exception as e:
        logger.error(f"Route matrix computation failed: {str(e)}")
        raise
```

## Future Enhancements

### Planned Features
1. **Real-time Updates**: Continuous route monitoring
2. **Machine Learning**: Predictive traffic analysis
3. **Multi-modal Routing**: Transit + driving combinations
4. **Advanced Caching**: Redis-based route caching
5. **Analytics Dashboard**: Route performance visualization

### API Improvements
1. **Bulk Operations**: Enhanced batch processing
2. **Streaming**: Real-time route updates
3. **Webhooks**: Event-driven updates
4. **GraphQL**: Flexible query interface

## Troubleshooting

### Common Issues

#### "API key not valid"
- Verify API key in environment variables
- Check Google Cloud Console API restrictions
- Ensure Routes API is enabled

#### "ZERO_RESULTS"
- Verify address format and spelling
- Check if locations exist in Google Maps
- Try alternative address formats

#### "REQUEST_DENIED" 
- Check API quotas and billing
- Verify API restrictions and allowed domains
- Ensure proper authentication

#### High Latency
- Reduce origins/destinations count
- Implement local caching
- Use more specific addresses
- Consider geographic clustering

### Debug Mode
Enable debug logging for detailed troubleshooting:

```python
import logging
logging.getLogger('app.request_api').setLevel(logging.DEBUG)
```

## Support and Resources

### Documentation Links
- [Google Routes API Documentation](https://developers.google.com/maps/documentation/routes)
- [Route Matrix API Reference](https://developers.google.com/maps/documentation/routes/compute_route_matrix)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

### Contact Information
For technical support and questions regarding the Google Routes API integration, please contact the TMS development team.

---

*Last Updated: January 2024*
*Version: 1.0.0* 