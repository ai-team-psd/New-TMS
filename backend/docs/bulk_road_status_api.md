# Bulk Road Status Update API

## Overview

The Bulk Road Status Update API allows you to efficiently update the traffic status of all roads in your system with a single request. This endpoint processes multiple roads in optimized batches, minimizing API calls while maximizing data accuracy.

## 🚀 **Key Features**

- **Single Request Processing**: Update all roads with one API call
- **Intelligent Batching**: Automatically optimizes API calls using Google Routes matrix
- **Real-time Traffic Data**: Gets current traffic conditions and duration
- **Database Integration**: Automatically updates road records
- **Historical Tracking**: Optional creation of historical records
- **Comprehensive Reporting**: Detailed success/failure statistics
- **Arabic Language Support**: Full RTL support for Arabic addresses

## 📋 **API Endpoints**

### 1. Bulk Status Update
**Endpoint**: `POST /api/v1/roads/bulk-status-update`

Updates traffic status for all roads in the system efficiently.

#### Request Body
```json
{
  "road_ids": ["uuid1", "uuid2"],  // Optional: specific roads (null = all roads)
  "max_roads": 100,                // Maximum roads to process
  "batch_size": 25,                // API batch size (max 25)
  "update_database": true,         // Whether to update road records
  "include_history": true          // Whether to create history records
}
```

#### Response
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
      "road_name": "شارع الأردن",
      "old_duration": "45 min",
      "new_duration": "52 min",
      "old_distance": "30.5 km",
      "new_distance": "30.5 km",
      "traffic_duration": "58 min",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ],
  "errors": [
    {
      "road_id": "456e7890-e89b-12d3-a456-426614174001",
      "road_name": "طريق البحر الميت",
      "error": "API returned condition: NOT_FOUND"
    }
  ],
  "summary": {
    "success_rate": 96.5,
    "average_processing_time_per_road": 0.53,
    "api_efficiency": 10.6,
    "batch_count": 8,
    "database_updated": true,
    "history_created": true
  }
}
```

## 🔧 **Usage Examples**

### Example 1: Update All Roads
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

### Example 2: Update Specific Roads (Dry Run)
```bash
curl -X POST "http://localhost:8000/api/v1/roads/bulk-status-update" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "road_ids": [
      "123e4567-e89b-12d3-a456-426614174000",
      "456e7890-e89b-12d3-a456-426614174001"
    ],
    "update_database": false,
    "include_history": false
  }'
```

### Example 3: Large Scale Processing
```bash
curl -X POST "http://localhost:8000/api/v1/roads/bulk-status-update" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "max_roads": 500,
    "batch_size": 20,
    "update_database": true,
    "include_history": false
  }'
```

## ⚡ **Performance Optimization**

### Intelligent Batching Algorithm
The API uses smart batching to minimize Google Routes API calls:

1. **Location Deduplication**: Removes duplicate start/end locations
2. **Matrix Optimization**: Groups roads with shared locations
3. **Batch Size Management**: Respects Google API limits (25x25 matrix)
4. **Fallback Processing**: Individual processing for complex batches

### Performance Metrics
- **API Efficiency**: Roads processed per API call (higher is better)
- **Processing Speed**: Average time per road (lower is better)
- **Success Rate**: Percentage of successful updates
- **Batch Optimization**: Number of batches vs total roads

### Example Performance Results
```json
{
  "summary": {
    "success_rate": 96.5,           // 96.5% success rate
    "average_processing_time_per_road": 0.53,  // 0.53 seconds per road
    "api_efficiency": 10.6,         // 10.6 roads per API call
    "batch_count": 8,               // 8 batches for 85 roads
    "database_updated": true,
    "history_created": true
  }
}
```

## 🛡️ **Error Handling**

### Common Error Scenarios
1. **API Quota Exceeded**: Google Routes API quota limits
2. **Invalid Locations**: Addresses not found by Google
3. **Network Timeouts**: Connection issues
4. **Database Errors**: Database update failures

### Error Response Structure
```json
{
  "errors": [
    {
      "road_id": "uuid",
      "road_name": "Road Name",
      "error": "Detailed error message"
    }
  ]
}
```

### Error Types
- `API returned condition: NOT_FOUND` - Location not found
- `API returned condition: ZERO_RESULTS` - No route available
- `Batch processing error: Network timeout` - Network issues
- `No matrix results returned` - API response issues

## 📊 **Database Updates**

### Road Record Updates
When `update_database: true`, the following fields are updated:
- `distance` - Updated distance with traffic
- `duration` - Base travel duration
- `duration_in_traffic` - Current traffic-aware duration
- `duration_time` - Duration in seconds
- `duration_in_traffic_time` - Traffic duration in seconds
- `updated_at` - Timestamp of last update

### Historical Records
When `include_history: true`, creates `HistoryRoads` records with:
- Complete road data snapshot
- API response data
- Traffic conditions
- Source information
- Timestamp

## 🔐 **Authentication & Authorization**

### Required Permissions
- **User Role**: Admin or Traffic Manager
- **Scope**: Road management permissions
- **API Access**: Google Routes API key configured

### Headers Required
```http
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json
```

## 📈 **Monitoring & Analytics**

### Key Metrics to Track
1. **Processing Time**: Monitor for performance degradation
2. **Success Rate**: Track API reliability
3. **API Usage**: Monitor Google Routes API quota
4. **Error Patterns**: Identify problematic locations

### Recommended Monitoring
```bash
# Check processing time trends
SELECT 
  DATE(created_at) as date,
  AVG(processing_time_seconds) as avg_processing_time,
  COUNT(*) as total_updates
FROM bulk_update_logs 
GROUP BY DATE(created_at)
ORDER BY date DESC;

# Monitor success rates
SELECT 
  success_rate,
  api_efficiency,
  total_roads_processed
FROM bulk_update_logs 
WHERE created_at >= NOW() - INTERVAL 7 DAY
ORDER BY created_at DESC;
```

## 🚀 **Best Practices**

### 1. Optimal Batch Sizing
```json
{
  "batch_size": 20,  // Recommended for most scenarios
  "max_roads": 100   // Process in manageable chunks
}
```

### 2. Scheduled Updates
```bash
# Cron job for regular updates (every 30 minutes)
*/30 * * * * curl -X POST "http://localhost:8000/api/v1/roads/bulk-status-update" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"max_roads": 200, "batch_size": 25}'
```

### 3. Error Recovery
```bash
# Retry failed roads
curl -X POST "http://localhost:8000/api/v1/roads/bulk-status-update" \
  -d '{
    "road_ids": ["failed_road_id_1", "failed_road_id_2"],
    "batch_size": 5
  }'
```

### 4. Performance Monitoring
```python
# Python monitoring script
import requests
import time

def monitor_bulk_update():
    start_time = time.time()
    
    response = requests.post(
        "http://localhost:8000/api/v1/roads/bulk-status-update",
        headers={"Authorization": f"Bearer {token}"},
        json={"max_roads": 50, "batch_size": 25}
    )
    
    processing_time = time.time() - start_time
    
    if response.status_code == 200:
        data = response.json()
        print(f"Success Rate: {data['summary']['success_rate']}%")
        print(f"API Efficiency: {data['summary']['api_efficiency']}")
        print(f"Total Time: {processing_time:.2f}s")
    
    return response.json()
```

## 🔧 **Configuration**

### Environment Variables
```bash
# Google Routes API
GOOGLE_MAPS_API_KEY=your_api_key_here

# Database
POSTGRES_SERVER=localhost
POSTGRES_DB=tms_db

# API Settings
API_V1_STR=/api/v1
```

### Rate Limiting
- **Google Routes API**: 100 requests per 100 seconds per user
- **Matrix Size**: Maximum 25 origins × 25 destinations per request
- **Recommended**: 20-25 batch size for optimal performance

## 📋 **Troubleshooting**

### Common Issues

#### 1. High API Usage
**Problem**: Too many API calls for number of roads
**Solution**: Increase batch size, check for duplicate locations

#### 2. Low Success Rate
**Problem**: Many roads failing to update
**Solution**: Check location data quality, verify API key

#### 3. Slow Processing
**Problem**: Long processing times
**Solution**: Reduce batch size, check network connectivity

#### 4. Database Errors
**Problem**: Updates failing to save
**Solution**: Check database connectivity, verify permissions

### Debug Mode
```json
{
  "max_roads": 5,
  "batch_size": 2,
  "update_database": false,  // Test without DB updates
  "include_history": false   // Skip history for testing
}
```

## 📚 **Related APIs**

- `GET /api/v1/roads/` - List all roads
- `POST /api/v1/roads/route-matrix` - Single route matrix
- `GET /api/v1/roads/route-matrix/preview` - Preview processing
- `POST /api/v1/roads/route-matrix/roads` - Matrix for existing roads

## 🔄 **Migration Guide**

### From Individual Updates
```python
# Old approach (inefficient)
for road in roads:
    update_single_road(road.id)

# New approach (efficient)
bulk_update_response = bulk_update_road_status({
    "max_roads": len(roads),
    "batch_size": 25
})
```

### From Manual Processing
```python
# Old manual matrix calls
for i, origin in enumerate(origins):
    for j, destination in enumerate(destinations):
        get_route_data(origin, destination)

# New bulk processing
bulk_update_road_status({
    "road_ids": road_ids,
    "batch_size": 25
})
``` 