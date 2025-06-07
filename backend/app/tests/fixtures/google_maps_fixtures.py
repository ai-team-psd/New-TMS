"""
Google Maps API test fixtures and mocks for traffic monitoring system.
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, AsyncMock
import uuid
from typing import Dict, List, Any


@pytest.fixture
def mock_google_maps_response():
    """Mock Google Maps Routes API response with realistic traffic data."""
    return {
        "responseTimestamp": datetime.now(timezone.utc).isoformat(),
        "elements": [
            {
                "status": {"code": "OK"},
                "condition": "ROUTE_EXISTS", 
                "distanceMeters": 2500,
                "duration": "420s",  # 7 minutes
                "staticDuration": "360s",  # 6 minutes without traffic
                "polyline": {
                    "encodedPolyline": "test_polyline_data"
                }
            },
            {
                "status": {"code": "OK"},
                "condition": "ROUTE_EXISTS",
                "distanceMeters": 1800,
                "duration": "540s",  # 9 minutes (heavy traffic)
                "staticDuration": "300s",  # 5 minutes without traffic
                "polyline": {
                    "encodedPolyline": "test_polyline_data_2"
                }
            }
        ]
    }


@pytest.fixture
def mock_traffic_jammed_response():
    """Mock response showing severe traffic jams."""
    return {
        "responseTimestamp": datetime.now(timezone.utc).isoformat(),
        "elements": [
            {
                "status": {"code": "OK"},
                "condition": "ROUTE_EXISTS",
                "distanceMeters": 3000,
                "duration": "1200s",  # 20 minutes
                "staticDuration": "600s",  # 10 minutes (100% delay = severe jam)
                "polyline": {
                    "encodedPolyline": "jammed_route_polyline"
                }
            }
        ]
    }


@pytest.fixture
def mock_api_error_response():
    """Mock API error responses for testing error handling."""
    return {
        "error": {
            "code": 400,
            "message": "INVALID_ARGUMENT",
            "details": "Invalid origin coordinates"
        }
    }


@pytest.fixture
def amman_test_roads():
    """Test roads data for Amman with realistic coordinates."""
    return [
        {
            "name": "King Abdullah II Street",
            "start": "31.9500,35.9200",
            "end": "31.9700,35.9400",
            "road_id": str(uuid.uuid4())
        },
        {
            "name": "Mecca Street",
            "start": "31.9200,35.8900", 
            "end": "31.9800,35.9300",
            "road_id": str(uuid.uuid4())
        },
        {
            "name": "Rainbow Street",
            "start": "31.9450,35.9280",
            "end": "31.9500,35.9320",
            "road_id": str(uuid.uuid4())
        }
    ]


@pytest.fixture
def mock_httpx_client():
    """Mock httpx.AsyncClient for HTTP requests."""
    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "responseTimestamp": datetime.now(timezone.utc).isoformat(),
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
    mock_client.post.return_value = mock_response
    return mock_client


class TrafficScenarios:
    """Predefined traffic scenarios for testing."""
    
    @staticmethod
    def smooth_traffic():
        """Traffic with minimal delays (TCI ≤ 0.1)."""
        return {
            "duration": "300s",      # 5 minutes
            "staticDuration": "290s", # 4:50 minutes (3.4% delay)
            "condition": "ROUTE_EXISTS"
        }
    
    @staticmethod  
    def light_traffic():
        """Light traffic congestion (0.1 < TCI ≤ 0.3)."""
        return {
            "duration": "390s",      # 6:30 minutes
            "staticDuration": "300s", # 5 minutes (30% delay)
            "condition": "ROUTE_EXISTS"
        }
    
    @staticmethod
    def moderate_traffic():
        """Moderate traffic congestion (0.3 < TCI ≤ 0.6)."""
        return {
            "duration": "480s",      # 8 minutes  
            "staticDuration": "300s", # 5 minutes (60% delay)
            "condition": "ROUTE_EXISTS"
        }
    
    @staticmethod
    def heavy_traffic():
        """Heavy traffic congestion (0.6 < TCI ≤ 1.0)."""
        return {
            "duration": "600s",      # 10 minutes
            "staticDuration": "300s", # 5 minutes (100% delay)
            "condition": "ROUTE_EXISTS"
        }
    
    @staticmethod
    def severe_traffic():
        """Severe traffic jam (TCI > 1.0)."""
        return {
            "duration": "900s",      # 15 minutes
            "staticDuration": "300s", # 5 minutes (200% delay)  
            "condition": "ROUTE_EXISTS"
        }


@pytest.fixture
def traffic_scenarios():
    """Provide traffic scenarios for parametrized testing."""
    return TrafficScenarios()


@pytest.fixture
def mock_rate_limiter():
    """Mock rate limiter for API calls."""
    class MockRateLimiter:
        def __init__(self):
            self.calls_made = 0
            self.reset_time = datetime.now() + timedelta(minutes=1)
        
        async def acquire(self):
            self.calls_made += 1
            if self.calls_made > 100:  # Simulate rate limit
                raise Exception("Rate limit exceeded")
            return True
    
    return MockRateLimiter()