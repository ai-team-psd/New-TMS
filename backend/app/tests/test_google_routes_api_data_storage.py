"""
Tests for GoogleRoutesAPIv2 data storage functionality used by monitor_all_roads_traffic.

Tests verify that traffic monitoring data is correctly stored in the HistoryRoads table
when roads are monitored through the GoogleRoutesAPIv2.monitor_road_traffic method.
"""

import pytest
import uuid
from unittest.mock import patch, MagicMock
from datetime import datetime
from sqlmodel import Session

from app.request_api import GoogleRoutesAPIv2, TrafficLevel
from app.models.models import Roads, HistoryRoads
from app.core.db import engine


class TestGoogleRoutesAPIDataStorage:
    """Test GoogleRoutesAPIv2 data storage to HistoryRoads table."""

    @patch('app.request_api.Session')
    @patch('app.request_api.requests.Session.post')
    def test_monitor_road_traffic_stores_history_data(self, mock_post, mock_session_class):
        """Test that monitor_road_traffic correctly stores data in HistoryRoads table."""
        # Setup session mock
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Setup API response mock
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "routes": [
                {
                    "duration": {"seconds": 480},  # 8 minutes current
                    "distanceMeters": 2200,
                    "polyline": {"encodedPolyline": "test_encoded_polyline"},
                    "legs": [
                        {
                            "staticDuration": {"seconds": 300}  # 5 minutes baseline
                        }
                    ],
                    "travelAdvisory": {
                        "speedReadingIntervals": []
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        # Create GoogleRoutesAPIv2 instance
        api = GoogleRoutesAPIv2()
        
        # Test data
        road_id = uuid.uuid4()
        road_name = "Test Road for Storage"
        start_location = "31.9500,35.9200"
        end_location = "31.9700,35.9400"
        
        # Execute monitor_road_traffic
        result = api.monitor_road_traffic(
            road_name=road_name,
            start_location=start_location,
            end_location=end_location,
            road_id=road_id
        )
        
        # Verify API call was made
        mock_post.assert_called_once()
        
        # Verify HistoryRoads record was created and added to session
        mock_session.add.assert_called()
        mock_session.commit.assert_called()
        mock_session.refresh.assert_called()
        
        # Get the HistoryRoads object that was added
        history_record_call = mock_session.add.call_args[0][0]
        
        # Verify it's a HistoryRoads instance (or mock representing one)
        assert hasattr(history_record_call, 'road_id')
        assert hasattr(history_record_call, 'road_name')
        assert hasattr(history_record_call, 'traffic_conditions')
        
        # Verify the result contains expected traffic analysis
        assert result["status"] == "ROUTE_FOUND"
        assert result["traffic_level"] == TrafficLevel.SEVERE  # 60% delay (480s vs 300s baseline)
        assert result["delay_percentage"] == 60.0
        assert result["is_jammed"] is True

    @patch('app.request_api.Session')
    @patch('app.request_api.requests.Session.post')
    def test_batch_monitor_roads_calls_individual_monitoring(self, mock_post, mock_session_class):
        """Test that batch_monitor_roads correctly calls individual road monitoring."""
        # Setup session mock
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Setup API response mock for successful route
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "routes": [
                {
                    "duration": {"seconds": 360},  # 6 minutes
                    "distanceMeters": 1800,
                    "polyline": {"encodedPolyline": "batch_test_polyline"},
                    "legs": [{"staticDuration": {"seconds": 300}}],  # 5 minutes baseline
                    "travelAdvisory": {"speedReadingIntervals": []}
                }
            ]
        }
        mock_post.return_value = mock_response
        
        # Create GoogleRoutesAPIv2 instance
        api = GoogleRoutesAPIv2()
        
        # Test data - multiple roads
        roads_list = [
            {
                "name": "Road 1",
                "start": "31.9500,35.9200",
                "end": "31.9700,35.9400",
                "road_id": uuid.uuid4()
            },
            {
                "name": "Road 2", 
                "start": "31.9600,35.9300",
                "end": "31.9800,35.9500",
                "road_id": uuid.uuid4()
            }
        ]
        
        # Execute batch monitoring
        result = api.batch_monitor_roads(roads_list)
        
        # Verify API was called for each road
        assert mock_post.call_count == 2
        
        # Verify database operations for each road
        assert mock_session.add.call_count == 2  # One HistoryRoads per road
        assert mock_session.commit.call_count == 2
        
        # Verify batch results
        assert result["total_roads"] == 2
        assert result["processed_roads"] == 2
        assert len(result["roads_analysis"]) == 2

    @patch('app.request_api.Session')
    def test_store_traffic_data_creates_history_record(self, mock_session_class):
        """Test that _store_traffic_data creates correct HistoryRoads record."""
        # Setup session mock
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Create GoogleRoutesAPIv2 instance
        api = GoogleRoutesAPIv2()
        
        # Test data
        road_id = uuid.uuid4()
        road_name = "Test Storage Road"
        route_result = {
            "origin": {"latitude": 31.9500, "longitude": 35.9200},
            "destination": {"latitude": 31.9700, "longitude": 35.9400},
            "distance_text": "2.2 كيلومتر",
            "current_duration_text": "8 دقيقة",
            "baseline_duration_seconds": 300,
            "current_duration_seconds": 480,
            "polyline": "encoded_polyline_test",
            "traffic_level": TrafficLevel.HEAVY,
            "delay_percentage": 60.0,
            "api_response": {"test": "data"}
        }
        
        # Execute _store_traffic_data
        api._store_traffic_data(road_id, road_name, route_result)
        
        # Verify session operations
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()
        mock_session.refresh.assert_called_once()
        mock_session.close.assert_called_once()
        
        # Get the HistoryRoads record that was added
        added_record = mock_session.add.call_args[0][0]
        
        # Verify HistoryRoads fields are populated correctly
        # Note: In real test, this would be a HistoryRoads instance
        # Here we verify the mock was called with correct data structure
        assert hasattr(added_record, 'road_id') 
        assert hasattr(added_record, 'road_name')
        assert hasattr(added_record, 'start_location')
        assert hasattr(added_record, 'end_location')
        assert hasattr(added_record, 'distance')
        assert hasattr(added_record, 'duration')
        assert hasattr(added_record, 'polyline')
        assert hasattr(added_record, 'traffic_conditions')

    @patch('app.request_api.Session')
    @patch('app.request_api.requests.Session.post')
    def test_monitor_road_traffic_handles_storage_error(self, mock_post, mock_session_class):
        """Test that monitoring continues even if storage fails."""
        # Setup successful API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "routes": [
                {
                    "duration": {"seconds": 360},
                    "distanceMeters": 1800,
                    "polyline": {"encodedPolyline": "test_polyline"},
                    "legs": [{"staticDuration": {"seconds": 300}}],
                    "travelAdvisory": {"speedReadingIntervals": []}
                }
            ]
        }
        mock_post.return_value = mock_response
        
        # Setup session to fail during storage
        mock_session = MagicMock()
        mock_session.add.side_effect = Exception("Database storage failed")
        mock_session_class.return_value = mock_session
        
        # Create API instance
        api = GoogleRoutesAPIv2()
        
        # This should not raise an exception despite storage failure
        with patch('app.request_api.app_logger') as mock_logger:
            result = api.monitor_road_traffic(
                road_name="Test Road",
                start_location="31.9500,35.9200", 
                end_location="31.9700,35.9400",
                road_id=uuid.uuid4()
            )
            
            # Verify traffic analysis still returns
            assert result["status"] == "ROUTE_FOUND"
            assert "traffic_level" in result
            
            # Verify error was logged
            mock_logger.error.assert_called()
            
            # Verify rollback was called
            mock_session.rollback.assert_called()


class TestHistoryRoadsDataModel:
    """Test HistoryRoads model integration with traffic monitoring."""

    def test_history_roads_model_fields(self):
        """Test that HistoryRoads model has all required fields for traffic data."""
        # This test verifies the model structure without database
        from app.models.models import HistoryRoads
        
        # Test that HistoryRoads has all required fields
        required_fields = [
            'id', 'road_id', 'road_name', 'start_location', 'end_location',
            'distance', 'duration', 'duration_in_traffic', 'polyline',
            'traffic_conditions', 'weather_conditions', 'source',
            'api_response', 'created_at', 'updated_at'
        ]
        
        # Get model fields
        model_fields = HistoryRoads.model_fields.keys()
        
        # Verify all required fields exist
        for field in required_fields:
            assert field in model_fields, f"Field '{field}' missing from HistoryRoads model"

    @patch('app.request_api.Session')
    def test_history_roads_creation_with_traffic_data(self, mock_session_class):
        """Test creating HistoryRoads record with real traffic monitoring data."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Import the actual model
        from app.models.models import HistoryRoads
        
        # Test data simulating traffic monitoring results
        road_id = uuid.uuid4()
        traffic_data = {
            "road_id": road_id,
            "road_name": "King Abdullah II Street",
            "start_location": "31.9500,35.9200",
            "end_location": "31.9700,35.9400", 
            "distance": "2.2 كيلومتر",
            "duration": "8 دقيقة",
            "duration_in_traffic": "8 دقيقة",
            "duration_in_traffic_time": "480",
            "duration_time": "300",
            "polyline": "encoded_polyline_data",
            "traffic_conditions": "Traffic Level: HEAVY (Delay: 60.0%)",
            "weather_conditions": "Unknown",
            "source": "Google Routes API v2 - Traffic Monitoring",
            "api_response": {"routes": [{"duration": {"seconds": 480}}]}
        }
        
        # Create HistoryRoads instance
        history_record = HistoryRoads(**traffic_data)
        
        # Verify record was created with correct data
        assert history_record.road_id == road_id
        assert history_record.road_name == "King Abdullah II Street"
        assert history_record.traffic_conditions == "Traffic Level: HEAVY (Delay: 60.0%)"
        assert history_record.source == "Google Routes API v2 - Traffic Monitoring"
        assert "routes" in history_record.api_response


@pytest.fixture
def mock_traffic_monitoring_session():
    """Fixture providing a mocked database session for traffic monitoring tests."""
    with patch('app.request_api.Session') as mock_session_class:
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        yield mock_session


@pytest.fixture
def mock_successful_api_response():
    """Fixture providing a successful Google Routes API response."""
    return {
        "routes": [
            {
                "duration": {"seconds": 420},  # 7 minutes
                "distanceMeters": 2000,
                "polyline": {"encodedPolyline": "fixture_encoded_polyline"},
                "legs": [
                    {
                        "staticDuration": {"seconds": 300},  # 5 minutes baseline
                        "duration": {"seconds": 420},
                        "distanceMeters": 2000
                    }
                ],
                "travelAdvisory": {
                    "speedReadingIntervals": [
                        {
                            "startPolylinePointIndex": 0,
                            "endPolylinePointIndex": 10,
                            "speed": "NORMAL"
                        }
                    ]
                }
            }
        ]
    }


class TestTrafficMonitoringIntegration:
    """Integration tests using fixtures."""

    @patch('app.request_api.requests.Session.post')
    def test_complete_traffic_monitoring_workflow(self, mock_post, mock_traffic_monitoring_session, 
                                                 mock_successful_api_response):
        """Test complete workflow from API call to database storage."""
        # Setup API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_successful_api_response
        mock_post.return_value = mock_response
        
        # Create API instance
        api = GoogleRoutesAPIv2()
        
        # Test complete monitoring workflow
        road_id = uuid.uuid4()
        result = api.monitor_road_traffic(
            road_name="Complete Workflow Test Road",
            start_location="31.9500,35.9200",
            end_location="31.9700,35.9400", 
            road_id=road_id
        )
        
        # Verify API was called
        mock_post.assert_called_once()
        
        # Verify traffic analysis
        assert result["status"] == "ROUTE_FOUND"
        assert result["traffic_level"] == TrafficLevel.MODERATE  # 40% delay
        assert result["delay_percentage"] == 40.0
        assert result["is_jammed"] is True
        
        # Verify database storage
        mock_traffic_monitoring_session.add.assert_called()
        mock_traffic_monitoring_session.commit.assert_called()
        
    def test_traffic_level_classification(self):
        """Test traffic level classification logic."""
        api = GoogleRoutesAPIv2()
        
        test_cases = [
            (300, 300, TrafficLevel.SMOOTH, False),    # No delay
            (315, 300, TrafficLevel.LIGHT, False),     # 5% delay
            (345, 300, TrafficLevel.MODERATE, True),   # 15% delay
            (390, 300, TrafficLevel.HEAVY, True),      # 30% delay
            (450, 300, TrafficLevel.SEVERE, True),     # 50% delay
        ]
        
        for current_duration, baseline_duration, expected_level, expected_jammed in test_cases:
            result = api._analyze_traffic_conditions(current_duration, baseline_duration)
            
            assert result["traffic_level"] == expected_level
            assert result["is_jammed"] == expected_jammed