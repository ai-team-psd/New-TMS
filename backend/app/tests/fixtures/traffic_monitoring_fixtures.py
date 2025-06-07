"""
Traffic Monitoring Test Fixtures

Provides mock data and fixtures for testing the Google Maps API traffic monitoring system.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List
from unittest.mock import MagicMock

import pytest

# Sample road data for testing
SAMPLE_ROADS_DATA = [
    {"name": "King Abdullah II Street", "start": "31.9500,35.9200", "end": "31.9700,35.9400"},
    {"name": "Mecca Street", "start": "31.9200,35.8900", "end": "31.9800,35.9300"},
    {"name": "Rainbow Street", "start": "31.9450,35.9280", "end": "31.9500,35.9320"},
    {"name": "Zahran Street", "start": "31.9400,35.9100", "end": "31.9600,35.9300"},
    {"name": "Queen Noor Street", "start": "31.9300,35.9100", "end": "31.9600,35.9300"},
]

# Mock Google Maps API responses
MOCK_MATRIX_RESPONSE_SUCCESS = {
    "originIndex": 0,
    "destinationIndex": 0,
    "status": {"code": "OK"},
    "elements": [
        {
            "originIndex": 0,
            "destinationIndex": 0,
            "status": {"code": "OK"},
            "duration": "1200s",  # 20 minutes
            "staticDuration": "900s",  # 15 minutes baseline
            "condition": "ROUTE_EXISTS"
        }
    ]
}

MOCK_MATRIX_RESPONSE_HEAVY_TRAFFIC = {
    "originIndex": 0,
    "destinationIndex": 0,
    "status": {"code": "OK"},
    "elements": [
        {
            "originIndex": 0,
            "destinationIndex": 0,
            "status": {"code": "OK"},
            "duration": "1800s",  # 30 minutes (100% delay)
            "staticDuration": "900s",  # 15 minutes baseline
            "condition": "ROUTE_EXISTS"
        }
    ]
}

MOCK_MATRIX_RESPONSE_ERROR = {
    "error": {
        "code": 400,
        "message": "Invalid request",
        "status": "INVALID_ARGUMENT"
    }
}

# Mock monitoring session result
MOCK_MONITORING_RESULT = {
    "timestamp": "2025-06-07T14:30:00Z",
    "monitoring_session_id": str(uuid.uuid4()),
    "total_roads": 5,
    "jammed_roads": 2,
    "api_calls_used": 1,
    "processing_strategy": "matrix",
    "execution_time_seconds": 5.2,
    "traffic_summary": {
        "SMOOTH": 2,
        "LIGHT": 1,
        "MODERATE": 1,
        "HEAVY": 1,
        "SEVERE": 0,
        "NO_DATA": 0
    },
    "roads_analysis": [
        {
            "road_name": "King Abdullah II Street",
            "road_index": 0,
            "start_location": "31.9500,35.9200",
            "end_location": "31.9700,35.9400",
            "traffic_level": "MODERATE",
            "traffic_congestion_index": 0.33,
            "delay_percentage": 33.3,
            "is_jammed": True,
            "current_duration_minutes": 20,
            "baseline_duration_minutes": 15,
            "delay_minutes": 5,
            "api_status": "OK",
            "traffic_condition": "ROUTE_EXISTS",
            "confidence_score": 1.0
        },
        {
            "road_name": "Mecca Street",
            "road_index": 1,
            "start_location": "31.9200,35.8900",
            "end_location": "31.9800,35.9300",
            "traffic_level": "SMOOTH",
            "traffic_congestion_index": 0.05,
            "delay_percentage": 5.0,
            "is_jammed": False,
            "current_duration_minutes": 12,
            "baseline_duration_minutes": 11,
            "delay_minutes": 1,
            "api_status": "OK",
            "traffic_condition": "ROUTE_EXISTS",
            "confidence_score": 1.0
        }
    ],
    "worst_jams": [
        {
            "road_name": "King Abdullah II Street",
            "delay_percentage": 33.3,
            "traffic_level": "MODERATE",
            "delay_minutes": 5,
            "current_duration_minutes": 20
        }
    ],
    "efficiency_metrics": {
        "unique_locations_found": 8,
        "matrix_elements_used": 25,
        "api_efficiency_percentage": 4.0,
        "strategy_chosen": "matrix",
        "api_calls_per_road": 0.2
    }
}


@pytest.fixture
def sample_roads_data():
    """Sample roads data for testing."""
    return SAMPLE_ROADS_DATA.copy()


@pytest.fixture
def mock_google_maps_success_response():
    """Mock successful Google Maps API response."""
    return MOCK_MATRIX_RESPONSE_SUCCESS.copy()


@pytest.fixture
def mock_google_maps_heavy_traffic_response():
    """Mock Google Maps API response with heavy traffic."""
    return MOCK_MATRIX_RESPONSE_HEAVY_TRAFFIC.copy()


@pytest.fixture
def mock_google_maps_error_response():
    """Mock Google Maps API error response."""
    return MOCK_MATRIX_RESPONSE_ERROR.copy()


@pytest.fixture
def mock_monitoring_result():
    """Mock traffic monitoring result."""
    return MOCK_MONITORING_RESULT.copy()


@pytest.fixture
def mock_httpx_client():
    """Mock httpx AsyncClient for testing."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = MOCK_MATRIX_RESPONSE_SUCCESS
    mock_client.post.return_value.__aenter__.return_value = mock_response
    return mock_client


@pytest.fixture
def traffic_test_data():
    """Comprehensive test data for traffic scenarios."""
    return {
        "smooth_traffic": {
            "duration": "900s",
            "staticDuration": "900s",
            "expected_tci": 0.0,
            "expected_level": "SMOOTH",
            "expected_jammed": False
        },
        "light_traffic": {
            "duration": "1080s",  # 20% delay
            "staticDuration": "900s",
            "expected_tci": 0.2,
            "expected_level": "LIGHT",
            "expected_jammed": False
        },
        "moderate_traffic": {
            "duration": "1350s",  # 50% delay
            "staticDuration": "900s",
            "expected_tci": 0.5,
            "expected_level": "MODERATE",
            "expected_jammed": True
        },
        "heavy_traffic": {
            "duration": "1800s",  # 100% delay
            "staticDuration": "900s",
            "expected_tci": 1.0,
            "expected_level": "HEAVY",
            "expected_jammed": True
        },
        "severe_traffic": {
            "duration": "2250s",  # 150% delay
            "staticDuration": "900s",
            "expected_tci": 1.5,
            "expected_level": "SEVERE",
            "expected_jammed": True
        }
    }


@pytest.fixture
def api_usage_scenarios():
    """Test scenarios for API usage tracking."""
    return [
        {
            "name": "low_usage",
            "calls_this_month": 100,
            "monthly_limit": 5000,
            "expected_percentage": 2.0,
            "expected_status": "safe"
        },
        {
            "name": "medium_usage",
            "calls_this_month": 2500,
            "monthly_limit": 5000,
            "expected_percentage": 50.0,
            "expected_status": "warning"
        },
        {
            "name": "high_usage",
            "calls_this_month": 4800,
            "monthly_limit": 5000,
            "expected_percentage": 96.0,
            "expected_status": "critical"
        }
    ]


@pytest.fixture
def time_scenarios():
    """Test scenarios for time-based functionality."""
    return {
        "working_hours": [
            {"hour": 7, "should_monitor": True},
            {"hour": 12, "should_monitor": True},
            {"hour": 21, "should_monitor": True},
        ],
        "non_working_hours": [
            {"hour": 6, "should_monitor": False},
            {"hour": 22, "should_monitor": False},
            {"hour": 2, "should_monitor": False},
        ]
    }


@pytest.fixture
def coordinate_test_data():
    """Test data for coordinate parsing and validation."""
    return {
        "valid_coordinates": [
            "31.9500,35.9200",
            "32.0569,35.8469",
            "31.7200,35.9900"
        ],
        "invalid_coordinates": [
            "invalid,coords",
            "31.9500",
            "31.9500,",
            ",35.9200",
            "91.0000,35.9200",  # Invalid latitude
            "31.9500,181.0000"  # Invalid longitude
        ]
    }


@pytest.fixture
def performance_test_data():
    """Test data for performance testing."""
    return {
        "small_dataset": SAMPLE_ROADS_DATA[:5],
        "medium_dataset": SAMPLE_ROADS_DATA * 6,  # 30 roads
        "large_dataset": SAMPLE_ROADS_DATA * 20,  # 100 roads
        "performance_thresholds": {
            "max_execution_time": 30.0,  # seconds
            "max_memory_usage": 100 * 1024 * 1024,  # 100MB
            "max_api_calls_per_30_roads": 10
        }
    }


@pytest.fixture
def error_scenarios():
    """Test scenarios for error handling."""
    return {
        "api_errors": [
            {"status_code": 400, "error": "INVALID_REQUEST"},
            {"status_code": 401, "error": "PERMISSION_DENIED"},
            {"status_code": 403, "error": "FORBIDDEN"},
            {"status_code": 429, "error": "RESOURCE_EXHAUSTED"},
            {"status_code": 500, "error": "INTERNAL"},
            {"status_code": 503, "error": "UNAVAILABLE"}
        ],
        "network_errors": [
            {"type": "timeout", "description": "Request timeout"},
            {"type": "connection", "description": "Connection error"},
            {"type": "dns", "description": "DNS resolution failed"}
        ]
    }


@pytest.fixture
def database_test_data():
    """Test data for database operations."""
    return {
        "traffic_monitoring_session": {
            "total_roads_monitored": 30,
            "jammed_roads_count": 8,
            "api_calls_used": 1,
            "processing_strategy": "matrix",
            "traffic_summary": {
                "SMOOTH": 15,
                "LIGHT": 7,
                "MODERATE": 5,
                "HEAVY": 2,
                "SEVERE": 1,
                "NO_DATA": 0
            },
            "efficiency_metrics": {
                "unique_locations_found": 18,
                "matrix_elements_used": 324,
                "api_efficiency_percentage": 52.0
            },
            "execution_time_seconds": 12.5
        },
        "google_api_usage": {
            "api_endpoint": "directions/v2:computeRouteMatrix",
            "request_count": 1,
            "elements_processed": 324,
            "cost_estimate": 0.005,
            "success_count": 30,
            "error_count": 0,
            "response_time_avg_ms": 1200.0
        }
    }