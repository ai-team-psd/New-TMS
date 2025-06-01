# MongoDB Sync Logic Improvements

## Overview

This document outlines the comprehensive improvements made to the MongoDB synchronization logic in the Traffic Management System (TMS). The improvements focus on connectivity checks, better error handling, performance optimization, and maintainability.

## Key Improvements Made

### 1. Enhanced MongoDB Connectivity Checks

#### Before
```python
# Basic connection without proper error handling
client = MongoClient(settings.MONGO_URI)
db = client[settings.MONGO_DB]
```

#### After
```python
# Robust connectivity check with timeout and validation
client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)
client.admin.command('ping')  # Test actual connectivity
```

### 2. New Utility Functions (`app/core/mongo.py`)

#### `check_mongo_connectivity(timeout_ms: int = 5000) -> tuple[bool, str]`
- Tests MongoDB connection with configurable timeout
- Returns connection status and detailed message
- Includes database accessibility validation
- Proper connection cleanup

#### `get_mongo_collections_info() -> dict`
- Analyzes MongoDB collections structure
- Identifies camera collections vs other collections
- Returns comprehensive collection statistics
- Error handling for collection access issues

### 3. Improved ANPRMinutely Initialization Logic (`app/core/db.py`)

#### Key Enhancements:
- **Connectivity First**: Always check MongoDB connectivity before processing
- **Smart Data Range Detection**: Analyzes MongoDB to find actual data range
- **Intelligent Start Point**: Compares PostgreSQL last record with MongoDB data availability
- **Progress Tracking**: Detailed logging with progress indicators and statistics
- **Batch Processing**: Configurable batch sizes for memory efficiency
- **Error Recovery**: Proper rollback and cleanup on failures

#### Flow Improvements:
1. **Pre-flight Checks**:
   - MongoDB connectivity validation
   - Collections discovery and validation
   - Data range analysis

2. **Smart Synchronization**:
   - Determines optimal start point
   - Respects MongoDB data boundaries
   - Skips unnecessary processing when data is up-to-date

3. **Performance Optimization**:
   - Batch commits for large datasets
   - Progress logging every 1000 records
   - Memory-efficient processing

4. **Comprehensive Logging**:
   - Detailed statistics and progress
   - Clear error messages with context
   - Processing time estimates

### 4. Enhanced Health Check Endpoints (`app/api/routes/utils.py`)

#### New Endpoints:

##### `/api/v1/utils/health-check/detailed`
- Comprehensive system health including MongoDB status
- Database connectivity validation
- Collection information and statistics

##### `/api/v1/utils/database-status`
- Detailed status for both PostgreSQL and MongoDB
- Connection pool information for PostgreSQL
- MongoDB collections analysis
- Error details for troubleshooting

### 5. Background Sync Tasks (`app/tasks.py`)

#### `sync_anpr_minutely_data(lookback_hours: int = 1, batch_size: int = 100)`
- Incremental synchronization for regular updates
- Configurable lookback period
- Detailed sync statistics and error reporting
- Recovery from last successful sync point

#### `check_mongodb_health()`
- Comprehensive MongoDB health monitoring
- Data freshness analysis
- Connection status validation
- Performance metrics collection

## Benefits of Improvements

### 1. Reliability
- **Connection Validation**: No more blind MongoDB connections
- **Error Recovery**: Proper rollback and cleanup on failures
- **Data Integrity**: Ensures synchronization accuracy

### 2. Performance
- **Batch Processing**: Memory-efficient handling of large datasets
- **Smart Start Points**: Avoids reprocessing existing data
- **Progress Tracking**: Clear visibility into long-running operations

### 3. Monitoring
- **Health Endpoints**: Real-time system status monitoring
- **Detailed Logging**: Comprehensive operational visibility
- **Statistics**: Performance and sync metrics

### 4. Maintainability
- **Modular Functions**: Reusable connectivity and info functions
- **Clear Error Messages**: Better debugging and troubleshooting
- **Consistent Patterns**: Standardized error handling across components

## Usage Examples

### Manual MongoDB Health Check
```python
from app.core.mongo import check_mongo_connectivity, get_mongo_collections_info

# Check connectivity
is_connected, message = check_mongo_connectivity()
print(f"MongoDB Status: {message}")

# Get collections info
info = get_mongo_collections_info()
print(f"Camera collections: {info['camera_collections']}")
```

### Trigger Manual Sync
```python
from app.tasks import sync_anpr_minutely_data

# Sync last 2 hours with batch size 200
stats = sync_anpr_minutely_data(lookback_hours=2, batch_size=200)
print(f"Sync status: {stats['status']}")
print(f"Records processed: {stats['total_records_processed']}")
```

### Health Check API Usage
```bash
# Simple health check (for Docker)
curl http://localhost:8000/api/v1/utils/health-check/

# Detailed health check
curl http://localhost:8000/api/v1/utils/health-check/detailed

# Database status
curl http://localhost:8000/api/v1/utils/database-status
```

## Configuration

### Environment Variables
```bash
# MongoDB connection with timeout considerations
MONGO_URI=mongodb://localhost:27017
MONGO_DB=anpr_database

# Connection timeout can be adjusted in code based on network conditions
```

### Logging Configuration
The improved logic uses structured logging with clear prefixes:
- `✅` for successful operations
- `❌` for errors and failures
- `📊` for statistics and metrics
- `📈` for progress updates

## Error Handling Patterns

### Connection Errors
```python
try:
    is_connected, message = check_mongo_connectivity(timeout_ms=5000)
    if not is_connected:
        logger.error(f"❌ MongoDB connectivity failed: {message}")
        return
except Exception as e:
    logger.error(f"❌ Unexpected error: {str(e)}")
```

### Sync Errors
```python
try:
    sync_stats = sync_anpr_minutely_data()
    if sync_stats["status"] != "success":
        logger.error(f"❌ Sync failed: {sync_stats['errors']}")
except Exception as e:
    logger.error(f"❌ Sync exception: {str(e)}")
```

## Monitoring and Alerting

### Key Metrics to Monitor
1. **MongoDB Connectivity**: `mongodb_connected` status
2. **Data Freshness**: `data_freshness_hours` should be < 1 hour
3. **Sync Success Rate**: Track `sync_stats["status"]` success/failure
4. **Processing Performance**: Monitor `total_records_processed` and processing time

### Alert Conditions
- MongoDB connectivity failure for > 5 minutes
- Data freshness > 2 hours old
- Sync failures > 3 consecutive attempts
- Processing time > expected thresholds

## Future Enhancements

### Planned Improvements
1. **Automated Retry Logic**: Exponential backoff for failed connections
2. **Parallel Processing**: Multi-threaded sync for large datasets
3. **Delta Sync**: Only sync changed/new records
4. **Compression**: Optimize data transfer for large collections
5. **Metrics Export**: Prometheus metrics for monitoring systems

### Configuration Options
1. **Sync Intervals**: Configurable sync frequency
2. **Batch Sizes**: Dynamic batch sizing based on system load
3. **Timeout Values**: Environment-configurable timeouts
4. **Retry Policies**: Configurable retry attempts and delays

## Testing

### Unit Tests
```python
def test_mongo_connectivity():
    is_connected, message = check_mongo_connectivity()
    assert isinstance(is_connected, bool)
    assert isinstance(message, str)

def test_collections_info():
    info = get_mongo_collections_info()
    assert "camera_collections" in info
    assert "total_collections" in info
```

### Integration Tests
```python
def test_sync_functionality():
    stats = sync_anpr_minutely_data(lookback_hours=1)
    assert stats["status"] in ["success", "no_data", "failed"]
    assert "total_records_processed" in stats
```

## Conclusion

These improvements provide a robust, reliable, and maintainable MongoDB synchronization system that:
- Prevents failures due to connectivity issues
- Provides comprehensive monitoring and debugging capabilities
- Optimizes performance for large-scale data processing
- Maintains data integrity and consistency
- Enables proactive monitoring and alerting

The enhanced system is production-ready and provides the foundation for scaling the ANPR data processing pipeline. 