# Traffic Monitoring System - Testing Guide

## Overview

This comprehensive testing guide covers best practices for testing FastAPI applications with external API integrations, specifically designed for our Google Maps-integrated traffic monitoring system.

## Table of Contents

1. [Testing Architecture](#testing-architecture)
2. [External API Testing](#external-api-testing)
3. [FastAPI Testing Patterns](#fastapi-testing-patterns)
4. [Performance Testing](#performance-testing)
5. [Advanced Testing Techniques](#advanced-testing-techniques)
6. [Running Tests](#running-tests)
7. [Coverage Requirements](#coverage-requirements)

## Testing Architecture

### Test Organization

```
tests/
├── fixtures/
│   └── google_maps_fixtures.py      # Mock data and fixtures
├── test_traffic_monitoring_api.py   # API integration tests
├── test_traffic_models.py           # Database model tests  
├── test_scheduled_tasks.py          # Background task tests
├── test_dependency_injection.py    # FastAPI dependency tests
├── test_performance.py             # Performance and load tests
├── conftest.py                      # Basic pytest configuration
└── conftest_advanced.py            # Advanced fixtures and setup
```

### Testing Pyramid

Our testing strategy follows the testing pyramid:

- **70% Unit Tests**: Fast, isolated tests for individual components
- **20% Integration Tests**: Test component interactions
- **10% End-to-End Tests**: Full system functionality tests

## External API Testing

### 1. Mocking Google Maps Routes API

```python
@pytest.fixture
def mock_google_maps_response():
    """Mock Google Maps API response."""
    return {
        "responseTimestamp": datetime.now(timezone.utc).isoformat(),
        "elements": [
            {
                "status": {"code": "OK"},
                "condition": "ROUTE_EXISTS",
                "distanceMeters": 2500,
                "duration": "420s",  # 7 minutes
                "staticDuration": "360s",  # 6 minutes without traffic
                "polyline": {"encodedPolyline": "test_polyline"}
            }
        ]
    }

@pytest.mark.asyncio
async def test_api_call_with_mocking(mock_google_maps_response):
    with patch('httpx.AsyncClient') as mock_client:
        # Setup mock response
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_google_maps_response
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
        
        # Test API call
        api_client = TrafficMonitoringAPI()
        result = await api_client.get_route_matrix_for_traffic_jams(
            ["31.9500,35.9200"], ["31.9700,35.9400"]
        )
        
        assert result == mock_google_maps_response
```

### 2. Testing Rate Limiting

```python
@pytest.mark.asyncio
async def test_rate_limiting_behavior():
    """Test API rate limiting handling."""
    with patch('httpx.AsyncClient') as mock_client:
        # Simulate rate limit response
        mock_response = AsyncMock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
        
        api_client = TrafficMonitoringAPI()
        
        with pytest.raises(HTTPException) as exc_info:
            await api_client.get_route_matrix_for_traffic_jams(
                ["31.9500,35.9200"], ["31.9700,35.9400"]
            )
        
        assert exc_info.value.status_code == 429
```

### 3. Testing Error Recovery

```python
@pytest.mark.asyncio
async def test_partial_api_failure_recovery():
    """Test recovery from partial API failures."""
    roads_list = [
        {"name": "Good Road", "start": "31.9500,35.9200", "end": "31.9700,35.9400"},
        {"name": "Bad Road", "start": "invalid,coordinates", "end": "31.9800,35.9500"}
    ]
    
    with patch('httpx.AsyncClient') as mock_client:
        # First call succeeds, second fails
        success_response = AsyncMock()
        success_response.status_code = 200
        success_response.json.return_value = {"elements": [{"status": {"code": "OK"}}]}
        
        error_response = AsyncMock()
        error_response.status_code = 400
        
        mock_client.return_value.__aenter__.return_value.post.side_effect = [
            success_response, error_response
        ]
        
        result = await traffic_monitor.monitor_30_roads_efficiently(roads_list)
        
        # Should handle partial failures gracefully
        assert result["total_roads"] == 2
        assert "error" not in result  # Should not fail completely
```

## FastAPI Testing Patterns

### 1. Testing Background Tasks with APScheduler

```python
@freeze_time("2024-01-15 10:30:00")  # Monday 10:30 AM
@patch('app.tasks.Session')
@patch('app.tasks.traffic_monitor.monitor_30_roads_efficiently')
def test_scheduled_traffic_monitoring(mock_monitor, mock_session):
    """Test scheduled traffic monitoring during working hours."""
    # Setup mocks
    mock_session_instance = MagicMock()
    mock_session.return_value = mock_session_instance
    mock_session_instance.exec.return_value.all.return_value = []
    
    mock_monitor.return_value = {
        "timestamp": "2024-01-15T10:30:00+00:00",
        "total_roads": 30,
        "jammed_roads": 8,
        "api_calls_used": 5,
        # ... other fields
    }
    
    monitor_amman_traffic()
    
    # Verify function was called during working hours
    mock_monitor.assert_called_once()
    mock_session_instance.add.assert_called()
```

### 2. Testing Database Models with JSON Fields

```python
def test_complex_json_field_storage(db_session, sample_road, sample_session):
    """Test storing complex data in JSON fields."""
    complex_api_data = {
        "route_details": {
            "waypoints": [{"lat": 31.9500, "lng": 35.9200}],
            "traffic_incidents": [
                {
                    "type": "accident",
                    "severity": "major",
                    "estimated_delay": 300
                }
            ]
        },
        "weather_conditions": {"temperature": 25, "humidity": 60}
    }
    
    traffic_data = TrafficMonitoring(
        road_id=sample_road.id,
        monitoring_session_id=sample_session.id,
        # ... other required fields
        api_response_data=complex_api_data
    )
    
    db_session.add(traffic_data)
    db_session.commit()
    db_session.refresh(traffic_data)
    
    # Verify complex JSON data is preserved
    saved_data = traffic_data.api_response_data
    assert saved_data["route_details"]["waypoints"][0]["lat"] == 31.9500
    assert saved_data["weather_conditions"]["temperature"] == 25
```

### 3. Testing Dependency Injection

```python
def test_dependency_override(mock_db_session, mock_current_user):
    """Test FastAPI dependency injection override."""
    def override_get_db():
        return mock_db_session
    
    def override_get_current_user():
        return mock_current_user
    
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    
    try:
        with TestClient(app) as client:
            response = client.post(f"{settings.API_V1_STR}/traffic/monitor")
            # Test with overridden dependencies
            assert response.status_code in [200, 422]  # 422 for validation errors
    finally:
        app.dependency_overrides.clear()
```

## Performance Testing

### 1. Testing API Efficiency

```python
@pytest.mark.asyncio
async def test_30_roads_monitoring_performance():
    """Test monitoring 30 roads within performance targets."""
    roads_list = SAMPLE_AMMAN_ROADS[:30]
    
    with patch('httpx.AsyncClient') as mock_client:
        # Setup mock for fast response
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "elements": [{"status": {"code": "OK"}, "duration": "360s"}] * 30
        }
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
        
        start_time = time.time()
        result = await traffic_monitor.monitor_30_roads_efficiently(roads_list)
        execution_time = time.time() - start_time
        
        # Performance targets
        assert execution_time < 30.0  # Complete within 30 seconds
        assert result["api_calls_used"] <= 10  # Minimize API usage
        assert result["total_roads"] == 30
```

### 2. Memory Usage Testing

```python
def test_memory_usage_large_dataset():
    """Test memory usage with large road datasets."""
    import tracemalloc
    
    tracemalloc.start()
    
    # Create large dataset
    large_roads = [
        {"name": f"Road {i}", "start": f"31.{950 + i % 50},{35.920}"}
        for i in range(1000)
    ]
    
    snapshot1 = tracemalloc.take_snapshot()
    
    # Process roads
    api_client = TrafficMonitoringAPI()
    origins, destinations, strategy = api_client._analyze_locations(large_roads)
    
    snapshot2 = tracemalloc.take_snapshot()
    
    # Calculate memory usage
    top_stats = snapshot2.compare_to(snapshot1, 'lineno')
    total_memory_mb = sum(stat.size_diff for stat in top_stats) / 1024 / 1024
    
    # Memory should be reasonable
    assert total_memory_mb < 100  # Less than 100MB
    
    tracemalloc.stop()
```

### 3. Concurrent Operations Testing

```python
@pytest.mark.asyncio
async def test_concurrent_monitoring_sessions():
    """Test multiple concurrent traffic monitoring sessions."""
    async def monitor_session(session_id):
        roads = [{"name": f"Road {session_id}-{i}"} for i in range(5)]
        return await traffic_monitor.monitor_30_roads_efficiently(roads)
    
    # Run 3 concurrent sessions
    tasks = [monitor_session(i) for i in range(3)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # All should complete successfully
    assert len(results) == 3
    for result in results:
        assert not isinstance(result, Exception)
```

## Advanced Testing Techniques

### 1. Parametrized Testing for Traffic Scenarios

```python
@pytest.mark.parametrize("current_duration,baseline_duration,expected_level", [
    ("300s", "290s", "SMOOTH"),    # 3.4% delay
    ("390s", "300s", "LIGHT"),     # 30% delay
    ("480s", "300s", "MODERATE"),  # 60% delay
    ("600s", "300s", "HEAVY"),     # 100% delay
    ("900s", "300s", "SEVERE"),    # 200% delay
])
def test_traffic_congestion_index_calculation(current_duration, baseline_duration, expected_level):
    """Test TCI calculations with various scenarios."""
    api_client = TrafficMonitoringAPI()
    element = {
        "duration": current_duration,
        "staticDuration": baseline_duration,
        "status": {"code": "OK"}
    }
    road = {"name": "Test Road", "start": "31.95,35.92", "end": "31.97,35.94"}
    
    result = api_client._calculate_road_traffic_metrics(road, element, 0)
    assert result["traffic_level"] == expected_level
```

### 2. Mocking DateTime for Time-Dependent Tests

```python
@freeze_time("2024-01-15 10:30:00")  # Working hours
def test_working_hours_logic():
    """Test time-dependent functionality with frozen time."""
    from app.tasks import monitor_amman_traffic
    
    with patch('app.tasks.Session') as mock_session:
        mock_session.return_value.exec.return_value.all.return_value = []
        
        monitor_amman_traffic()
        
        # Should run during working hours
        mock_session.return_value.exec.assert_called()

@freeze_time("2024-01-15 02:30:00")  # Outside working hours
def test_outside_working_hours():
    """Test functionality outside working hours."""
    with patch('app.tasks.app_logger') as mock_logger:
        monitor_amman_traffic()
        
        mock_logger.info.assert_called_with(
            "Traffic monitoring skipped - outside monitoring hours (7 AM - 9 PM)"
        )
```

### 3. Complex Fixture Setup

```python
@pytest.fixture
def traffic_test_environment(db_session):
    """Complex fixture for complete test environment."""
    # Create test roads
    roads = [Roads(road_name=f"Test Road {i}") for i in range(5)]
    for road in roads:
        db_session.add(road)
    db_session.commit()
    
    # Create monitoring session
    session = TrafficMonitoringSession(
        total_roads_monitored=5,
        status=TrafficMonitoringStatus.active
    )
    db_session.add(session)
    db_session.commit()
    
    # Create traffic records
    traffic_records = []
    for road in roads:
        traffic = TrafficMonitoring(
            road_id=road.id,
            monitoring_session_id=session.id,
            traffic_level=TrafficLevel.moderate
        )
        traffic_records.append(traffic)
        db_session.add(traffic)
    
    db_session.commit()
    
    return {
        "roads": roads,
        "session": session,
        "traffic_records": traffic_records
    }
```

## Running Tests

### Using the Test Runner

```bash
# Run all tests
python test_runner.py all

# Run unit tests only
python test_runner.py unit

# Run integration tests
python test_runner.py integration

# Run performance tests
python test_runner.py performance

# Run specific test
python test_runner.py test test_traffic_monitoring_api

# Generate coverage report
python test_runner.py coverage

# Check test quality
python test_runner.py --quality
```

### Using pytest directly

```bash
# Run all tests with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest app/tests/test_traffic_monitoring_api.py -v

# Run tests matching pattern
pytest -k "test_api" -v

# Run tests with specific markers
pytest -m "not slow" -v

# Run failed tests only
pytest --lf -v
```

## Coverage Requirements

### Minimum Coverage Targets

- **Overall Coverage**: 80%
- **Critical Components**: 90%
  - `app/new_api_request.py`
  - `app/models/models.py`
  - `app/tasks.py`
- **API Routes**: 85%
- **Database Models**: 90%

### Coverage Exclusions

The following are excluded from coverage requirements:
- Test files (`app/tests/*`)
- Migration files (`app/alembic/*`)
- Configuration files
- `__init__.py` files

### Coverage Reports

Coverage reports are generated in multiple formats:
- **Terminal**: Real-time feedback during test runs
- **HTML**: Detailed interactive report (`htmlcov/index.html`)
- **XML**: For CI/CD integration (`coverage.xml`)

## Best Practices Summary

### 1. External API Testing
- ✅ Always mock external API calls
- ✅ Test various response scenarios (success, failure, timeout)
- ✅ Test rate limiting and error recovery
- ✅ Use realistic test data from actual API responses

### 2. FastAPI Testing
- ✅ Use dependency injection overrides for testing
- ✅ Test background tasks with time mocking
- ✅ Test database models with relationships and JSON fields
- ✅ Use async test patterns for async endpoints

### 3. Performance Testing
- ✅ Set clear performance targets
- ✅ Test with realistic data volumes
- ✅ Monitor memory usage and resource consumption
- ✅ Test concurrent operations and thread safety

### 4. Test Organization
- ✅ Follow the testing pyramid (70% unit, 20% integration, 10% e2e)
- ✅ Use clear, descriptive test names
- ✅ Group related tests in classes
- ✅ Use fixtures for common setup

### 5. Quality Assurance
- ✅ Maintain high test coverage (80%+)
- ✅ Use parametrized tests for multiple scenarios
- ✅ Test error conditions and edge cases
- ✅ Regular test review and refactoring

This testing guide provides a comprehensive foundation for testing FastAPI applications with external API integrations, specifically tailored for traffic monitoring systems using Google Maps APIs.