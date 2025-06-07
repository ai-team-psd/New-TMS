"""
Advanced pytest configuration for traffic monitoring system.
Includes fixtures for complex test scenarios, database management, and mocking.
"""

import pytest
import asyncio
from datetime import datetime, timezone, timedelta
import uuid
from unittest.mock import MagicMock, patch, AsyncMock
from typing import Generator, Dict, List, Any

from sqlmodel import Session, create_engine, SQLModel
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.db import get_db
from app.main import app
from app.models.models import (
    User, UserRole, Roads, TrafficMonitoring, TrafficMonitoringSession,
    TrafficLevel, TrafficMonitoringStatus, GoogleMapsAPIUsage
)


# Test Database Configuration
TEST_DATABASE_URL = "sqlite:///./test_traffic_monitoring.db"
test_engine = create_engine(TEST_DATABASE_URL, echo=False, connect_args={"check_same_thread": False})


@pytest.fixture(scope="session")
def test_db_setup():
    """Set up test database schema."""
    SQLModel.metadata.create_all(test_engine)
    yield
    SQLModel.metadata.drop_all(test_engine)


@pytest.fixture
def test_session(test_db_setup):
    """Create a test database session."""
    with Session(test_engine) as session:
        yield session


@pytest.fixture
def client_with_test_db(test_session):
    """Create test client with test database."""
    def get_test_db():
        return test_session
    
    app.dependency_overrides[get_db] = get_test_db
    
    with TestClient(app) as client:
        yield client
    
    app.dependency_overrides.clear()


@pytest.fixture
def admin_user(test_session) -> User:
    """Create admin user for testing."""
    user = User(
        email="admin@test.com",
        full_name="Test Admin",
        role=UserRole.admin,
        is_active=True,
        is_superuser=True,
        hashed_password="fake_hashed_password"
    )
    test_session.add(user)
    test_session.commit()
    test_session.refresh(user)
    return user


@pytest.fixture
def regular_user(test_session) -> User:
    """Create regular user for testing."""
    user = User(
        email="user@test.com",
        full_name="Test User",
        role=UserRole.user,
        is_active=True,
        is_superuser=False,
        hashed_password="fake_hashed_password"
    )
    test_session.add(user)
    test_session.commit()
    test_session.refresh(user)
    return user


@pytest.fixture
def sample_roads(test_session) -> List[Roads]:
    """Create sample roads for testing."""
    roads_data = [
        {
            "road_name": "King Abdullah II Street",
            "start_location": "31.9500,35.9200",
            "end_location": "31.9700,35.9400",
            "distance": "2.5 km",
            "duration": "5 min",
            "duration_in_traffic": "7 min",
            "duration_time": "300",
            "duration_in_traffic_time": "420",
            "polyline": "test_polyline_1"
        },
        {
            "road_name": "Mecca Street",
            "start_location": "31.9200,35.8900",
            "end_location": "31.9800,35.9300",
            "distance": "4.2 km",
            "duration": "8 min",
            "duration_in_traffic": "12 min",
            "duration_time": "480",
            "duration_in_traffic_time": "720",
            "polyline": "test_polyline_2"
        },
        {
            "road_name": "Rainbow Street",
            "start_location": "31.9450,35.9280",
            "end_location": "31.9500,35.9320",
            "distance": "0.8 km",
            "duration": "2 min",
            "duration_in_traffic": "3 min",
            "duration_time": "120",
            "duration_in_traffic_time": "180",
            "polyline": "test_polyline_3"
        }
    ]
    
    roads = []
    for road_data in roads_data:
        road = Roads(**road_data)
        roads.append(road)
        test_session.add(road)
    
    test_session.commit()
    for road in roads:
        test_session.refresh(road)
    
    return roads


@pytest.fixture
def traffic_monitoring_session(test_session) -> TrafficMonitoringSession:
    """Create traffic monitoring session for testing."""
    session_data = TrafficMonitoringSession(
        total_roads_monitored=30,
        jammed_roads_count=8,
        api_calls_used=5,
        processing_strategy="matrix",
        traffic_summary={
            "SMOOTH": 12,
            "LIGHT": 6,
            "MODERATE": 4,
            "HEAVY": 6,
            "SEVERE": 2
        },
        efficiency_metrics={
            "unique_locations_found": 25,
            "matrix_elements_used": 100,
            "api_efficiency_percentage": 16.0,
            "strategy_chosen": "matrix"
        },
        worst_jams=[
            {
                "road_name": "King Abdullah II Street",
                "delay_percentage": 95.5,
                "traffic_level": "SEVERE",
                "delay_minutes": 12
            }
        ],
        status=TrafficMonitoringStatus.active,
        execution_time_seconds=15.2,
        session_start=datetime.now(timezone.utc),
        session_end=datetime.now(timezone.utc) + timedelta(seconds=15)
    )
    test_session.add(session_data)
    test_session.commit()
    test_session.refresh(session_data)
    return session_data


@pytest.fixture
def traffic_monitoring_data(test_session, sample_roads, traffic_monitoring_session) -> List[TrafficMonitoring]:
    """Create traffic monitoring data for testing."""
    traffic_data = []
    
    traffic_levels = [TrafficLevel.light, TrafficLevel.moderate, TrafficLevel.heavy]
    tci_values = [0.2, 0.45, 0.8]
    
    for i, (road, level, tci) in enumerate(zip(sample_roads, traffic_levels, tci_values)):
        traffic = TrafficMonitoring(
            road_id=road.id,
            monitoring_session_id=traffic_monitoring_session.id,
            traffic_level=level,
            traffic_congestion_index=tci,
            delay_percentage=tci * 100,
            current_duration_minutes=5 + int(tci * 10),
            baseline_duration_minutes=5,
            delay_minutes=int(tci * 10),
            is_jammed=tci > 0.3,
            departure_time=datetime.now(timezone.utc),
            api_response_data={
                "road_name": road.road_name,
                "api_status": "OK",
                "confidence_score": 0.9
            },
            processing_strategy="matrix",
            api_calls_used=1,
            confidence_score=0.9
        )
        traffic_data.append(traffic)
        test_session.add(traffic)
    
    test_session.commit()
    for traffic in traffic_data:
        test_session.refresh(traffic)
    
    return traffic_data


@pytest.fixture
def google_maps_api_usage_data(test_session) -> List[GoogleMapsAPIUsage]:
    """Create Google Maps API usage data for testing."""
    usage_data = []
    
    # Create usage data for current month
    base_date = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    for day in range(1, 16):  # 15 days of data
        for hour in [8, 12, 16, 20]:  # 4 times per day
            usage = GoogleMapsAPIUsage(
                api_endpoint="directions/v2:computeRouteMatrix",
                request_count=5,
                elements_processed=150,
                cost_estimate=0.025,
                request_date=base_date + timedelta(days=day-1, hours=hour),
                success_count=5,
                error_count=0,
                response_time_avg_ms=250.5
            )
            usage_data.append(usage)
            test_session.add(usage)
    
    test_session.commit()
    for usage in usage_data:
        test_session.refresh(usage)
    
    return usage_data


# Mock Fixtures

@pytest.fixture
def mock_google_maps_client():
    """Mock Google Maps API client."""
    class MockGoogleMapsClient:
        def __init__(self):
            self.call_count = 0
            self.responses = []
            self.should_fail = False
            self.failure_rate = 0.0
        
        async def make_request(self, origins, destinations):
            self.call_count += 1
            
            if self.should_fail or (self.failure_rate > 0 and self.call_count % int(1/self.failure_rate) == 0):
                raise Exception("Mock API failure")
            
            if self.responses:
                return self.responses[0]
            
            # Default response
            return {
                "responseTimestamp": datetime.now(timezone.utc).isoformat(),
                "elements": [
                    {
                        "status": {"code": "OK"},
                        "condition": "ROUTE_EXISTS",
                        "distanceMeters": 2000,
                        "duration": "360s",
                        "staticDuration": "300s",
                        "polyline": {"encodedPolyline": "mock_polyline"}
                    }
                ] * len(origins) * len(destinations)
            }
        
        def add_response(self, response):
            self.responses.append(response)
        
        def set_failure_rate(self, rate):
            self.failure_rate = rate
        
        def reset(self):
            self.call_count = 0
            self.responses = []
            self.should_fail = False
            self.failure_rate = 0.0
    
    return MockGoogleMapsClient()


@pytest.fixture
def mock_httpx_responses():
    """Mock httpx responses for different scenarios."""
    return {
        "success": {
            "status_code": 200,
            "json_data": {
                "responseTimestamp": "2024-01-15T10:30:00Z",
                "elements": [
                    {
                        "status": {"code": "OK"},
                        "condition": "ROUTE_EXISTS",
                        "distanceMeters": 2000,
                        "duration": "360s",
                        "staticDuration": "300s"
                    }
                ]
            }
        },
        "rate_limited": {
            "status_code": 429,
            "text": "Rate limit exceeded"
        },
        "api_error": {
            "status_code": 400,
            "text": "Invalid request parameters"
        },
        "server_error": {
            "status_code": 500,
            "text": "Internal server error"
        },
        "timeout": Exception("Request timeout"),
        "network_error": Exception("Network connection failed")
    }


@pytest.fixture
def traffic_scenarios():
    """Traffic test scenarios with different congestion levels."""
    return {
        "smooth_traffic": {
            "roads": [
                {"name": "Highway 1", "start": "31.9500,35.9200", "end": "31.9700,35.9400"},
                {"name": "Highway 2", "start": "31.9600,35.9300", "end": "31.9800,35.9500"}
            ],
            "api_response": {
                "elements": [
                    {"duration": "300s", "staticDuration": "290s", "status": {"code": "OK"}},  # 3.4% delay
                    {"duration": "480s", "staticDuration": "470s", "status": {"code": "OK"}}   # 2.1% delay
                ]
            },
            "expected_jams": 0
        },
        "heavy_traffic": {
            "roads": [
                {"name": "City Center", "start": "31.9400,35.9100", "end": "31.9600,35.9300"},
                {"name": "Business District", "start": "31.9550,35.9250", "end": "31.9750,35.9450"}
            ],
            "api_response": {
                "elements": [
                    {"duration": "900s", "staticDuration": "300s", "status": {"code": "OK"}},  # 200% delay
                    {"duration": "720s", "staticDuration": "400s", "status": {"code": "OK"}}   # 80% delay
                ]
            },
            "expected_jams": 2
        },
        "mixed_traffic": {
            "roads": [
                {"name": "Suburban Road", "start": "31.9300,35.9000", "end": "31.9500,35.9200"},
                {"name": "Downtown Street", "start": "31.9450,35.9280", "end": "31.9500,35.9320"},
                {"name": "Airport Highway", "start": "31.9000,35.9700", "end": "31.7200,35.9900"}
            ],
            "api_response": {
                "elements": [
                    {"duration": "320s", "staticDuration": "300s", "status": {"code": "OK"}},  # 6.7% delay (smooth)
                    {"duration": "480s", "staticDuration": "300s", "status": {"code": "OK"}},  # 60% delay (moderate)
                    {"duration": "1200s", "staticDuration": "600s", "status": {"code": "OK"}}  # 100% delay (heavy)
                ]
            },
            "expected_jams": 2  # moderate and heavy are considered jammed (TCI > 0.3)
        }
    }


# Performance Testing Fixtures

@pytest.fixture
def performance_test_data():
    """Large dataset for performance testing."""
    return {
        "small_dataset": [
            {"name": f"Road {i}", "start": f"31.{950 + i},{35.920}", "end": f"31.{970 + i},{35.940}"}
            for i in range(10)
        ],
        "medium_dataset": [
            {"name": f"Road {i}", "start": f"31.{950 + i % 20},{35.920}", "end": f"31.{970 + i % 20},{35.940}"}
            for i in range(50)
        ],
        "large_dataset": [
            {"name": f"Road {i}", "start": f"31.{950 + i % 100},{35.920}", "end": f"31.{970 + i % 100},{35.940}"}
            for i in range(500)
        ]
    }


@pytest.fixture
def time_series_data():
    """Time series data for testing temporal patterns."""
    base_time = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    
    return {
        "hourly_data": [
            {
                "timestamp": base_time + timedelta(hours=i),
                "traffic_level": "HEAVY" if 7 <= i <= 9 or 17 <= i <= 19 else "LIGHT",
                "jam_count": 8 if 7 <= i <= 9 or 17 <= i <= 19 else 2
            }
            for i in range(24)
        ],
        "daily_data": [
            {
                "date": base_time + timedelta(days=i),
                "avg_delay": 15.5 + (i % 7) * 5,  # Weekly pattern
                "peak_jams": 12 if i % 7 in [0, 6] else 8  # Weekends vs weekdays
            }
            for i in range(30)
        ]
    }


# Async Testing Fixtures

@pytest.fixture
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def async_mock_client():
    """Async mock client for testing."""
    class AsyncMockClient:
        def __init__(self):
            self.requests = []
            self.responses = []
            self.delay = 0.0
        
        async def post(self, url, **kwargs):
            await asyncio.sleep(self.delay)  # Simulate network delay
            
            self.requests.append({"url": url, "kwargs": kwargs})
            
            if self.responses:
                response_data = self.responses.pop(0)
            else:
                response_data = {
                    "status_code": 200,
                    "json_data": {"elements": [{"status": {"code": "OK"}}]}
                }
            
            mock_response = AsyncMock()
            mock_response.status_code = response_data.get("status_code", 200)
            
            if "json_data" in response_data:
                mock_response.json.return_value = response_data["json_data"]
            if "text" in response_data:
                mock_response.text = response_data["text"]
            
            return mock_response
        
        def add_response(self, response_data):
            self.responses.append(response_data)
        
        def set_delay(self, delay):
            self.delay = delay
    
    return AsyncMockClient()


# Configuration Fixtures

@pytest.fixture(autouse=True)
def test_settings():
    """Override settings for testing."""
    original_settings = {}
    
    # Store original values
    test_overrides = {
        "TESTING": True,
        "GOOGLE_MAPS_API_KEY": "test_api_key",
        "DATABASE_URL": TEST_DATABASE_URL,
    }
    
    for key, value in test_overrides.items():
        if hasattr(settings, key):
            original_settings[key] = getattr(settings, key)
        setattr(settings, key, value)
    
    yield
    
    # Restore original values
    for key, value in original_settings.items():
        setattr(settings, key, value)


@pytest.fixture
def mock_logger():
    """Mock logger for testing log messages."""
    return MagicMock()


# Custom Pytest Markers

def pytest_configure(config):
    """Configure custom pytest markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "performance: marks tests as performance tests"
    )
    config.addinivalue_line(
        "markers", "external_api: marks tests that require external API access"
    )


# Test Data Factories

class TrafficDataFactory:
    """Factory for creating test traffic data."""
    
    @staticmethod
    def create_road(name: str = None, start: str = None, end: str = None) -> Dict[str, Any]:
        """Create road data."""
        return {
            "name": name or f"Test Road {uuid.uuid4().hex[:8]}",
            "start": start or "31.9500,35.9200",
            "end": end or "31.9700,35.9400"
        }
    
    @staticmethod
    def create_api_response(elements_count: int = 1, traffic_level: str = "normal") -> Dict[str, Any]:
        """Create API response data."""
        if traffic_level == "smooth":
            duration_multiplier = 1.05  # 5% delay
        elif traffic_level == "moderate":
            duration_multiplier = 1.5   # 50% delay
        elif traffic_level == "heavy":
            duration_multiplier = 2.0   # 100% delay
        else:  # normal
            duration_multiplier = 1.2   # 20% delay
        
        base_duration = 300  # 5 minutes
        traffic_duration = int(base_duration * duration_multiplier)
        
        elements = []
        for i in range(elements_count):
            elements.append({
                "status": {"code": "OK"},
                "condition": "ROUTE_EXISTS",
                "distanceMeters": 2000 + (i * 100),
                "duration": f"{traffic_duration + (i * 10)}s",
                "staticDuration": f"{base_duration + (i * 10)}s",
                "polyline": {"encodedPolyline": f"test_polyline_{i}"}
            })
        
        return {
            "responseTimestamp": datetime.now(timezone.utc).isoformat(),
            "elements": elements
        }


@pytest.fixture
def traffic_data_factory():
    """Provide traffic data factory for tests."""
    return TrafficDataFactory()