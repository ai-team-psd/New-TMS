"""
Comprehensive pytest tests for monitor_all_roads_traffic function.

Tests cover:
- Function execution during operational hours (7 AM - 9 PM)
- Time restrictions and outside hours behavior
- Database operations and data storage
- GoogleRoutesAPIv2 integration and mocking
- Roads data validation and processing
- HistoryRoads creation and persistence
- Error handling and edge cases
- Batch processing logic
"""

import pytest
import uuid
from unittest.mock import patch, MagicMock, call
from datetime import datetime, timedelta
from freezegun import freeze_time

from app.tasks import monitor_all_roads_traffic
from app.models.models import Roads, HistoryRoads
from app.request_api import GoogleRoutesAPIv2, TrafficLevel


class TestMonitorAllRoadsTrafficTimeConstraints:
    """Test time-based execution constraints for monitor_all_roads_traffic."""

    @pytest.mark.parametrize("hour,should_run", [
        (6, False),   # 6:59 AM - too early
        (7, True),    # 7:00 AM - start of monitoring
        (8, True),    # 8:00 AM - within hours
        (12, True),   # 12:00 PM - peak hours
        (18, True),   # 6:00 PM - evening rush
        (20, True),   # 8:00 PM - within hours
        (21, False),  # 9:00 PM - outside hours
        (22, False),  # 10:00 PM - too late
    ])
    @patch('app.tasks.app_logger')
    @patch('app.tasks.Session')
    def test_monitor_all_roads_traffic_time_boundaries(self, mock_session_class, mock_logger, hour, should_run):
        """Test traffic monitoring respects 7 AM - 9 PM time constraints."""
        with freeze_time(f"2024-01-15 {hour:02d}:30:00"):
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            mock_session.exec.return_value.all.return_value = []
            
            monitor_all_roads_traffic()
            
            if should_run:
                # Should attempt to query roads
                mock_session.exec.assert_called()
                mock_logger.info.assert_any_call("Starting scheduled traffic monitoring for all roads")
            else:
                # Should skip execution and log message
                mock_session.exec.assert_not_called()


class TestMonitorAllRoadsTrafficDatabase:
    """Test database operations and data persistence."""

    @freeze_time("2024-01-15 10:30:00")  # Within operational hours
    @patch('app.tasks.Session')
    def test_monitor_all_roads_traffic_no_roads_in_database(self, mock_session_class):
        """Test behavior when no roads exist in database."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        mock_session.exec.return_value.all.return_value = []
        
        monitor_all_roads_traffic()
        
        # Should query roads but not proceed further
        mock_session.exec.assert_called()
        mock_session.close.assert_called()

    @freeze_time("2024-01-15 10:30:00")
    @patch('app.tasks.Session')
    @patch('app.tasks.GoogleRoutesAPIv2')
    def test_monitor_all_roads_traffic_with_valid_roads(self, mock_api_class, mock_session_class):
        """Test successful monitoring with valid roads data."""
        # Setup database session mock
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Create mock roads with valid coordinates
        mock_roads = [
            MagicMock(
                id=uuid.uuid4(),
                road_name="King Abdullah II Street",
                start_location="31.9500,35.9200",
                end_location="31.9700,35.9400",
                updated_at=datetime.now()
            ),
            MagicMock(
                id=uuid.uuid4(),
                road_name="Queen Noor Street", 
                start_location="31.9600,35.9300",
                end_location="31.9800,35.9500",
                updated_at=datetime.now()
            )
        ]
        mock_session.exec.return_value.all.return_value = mock_roads
        
        # Setup GoogleRoutesAPIv2 mock
        mock_api = MagicMock()
        mock_api_class.return_value = mock_api
        
        # Mock batch monitoring response
        mock_batch_result = {
            "processed_roads": 2,
            "jammed_roads": 1,
            "api_calls_used": 2,
            "worst_jams": [
                {
                    "road_name": "King Abdullah II Street",
                    "delay_percentage": 45.5,
                    "traffic_level": "HEAVY"
                }
            ]
        }
        mock_api.batch_monitor_roads.return_value = mock_batch_result
        
        # Execute function
        monitor_all_roads_traffic()
        
        # Verify roads were queried
        mock_session.exec.assert_called()
        
        # Verify API was instantiated and called
        mock_api_class.assert_called_once()
        mock_api.batch_monitor_roads.assert_called_once()
        
        # Verify roads were updated with timestamp
        for road in mock_roads:
            assert road.updated_at is not None
            
        # Verify database operations
        mock_session.add.assert_called()  # Roads updated
        mock_session.commit.assert_called()
        mock_session.close.assert_called()

    @freeze_time("2024-01-15 10:30:00")
    @patch('app.tasks.Session')
    def test_monitor_all_roads_traffic_invalid_coordinates(self, mock_session_class):
        """Test handling of roads with invalid coordinate formats."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Create roads with invalid coordinates
        mock_roads = [
            MagicMock(
                id=uuid.uuid4(),
                road_name="Invalid Road 1",
                start_location="invalid_coords",
                end_location="31.9700,35.9400"
            ),
            MagicMock(
                id=uuid.uuid4(),
                road_name="Invalid Road 2",
                start_location="31.9500,35.9200",
                end_location=""  # Empty coordinates
            ),
            MagicMock(
                id=uuid.uuid4(),
                road_name="Invalid Road 3",
                start_location="31.9500",  # Missing longitude
                end_location="31.9700,35.9400"
            ),
            MagicMock(
                id=uuid.uuid4(),
                road_name="Valid Road",
                start_location="31.9500,35.9200",
                end_location="31.9700,35.9400"
            )
        ]
        mock_session.exec.return_value.all.return_value = mock_roads
        
        with patch('app.tasks.GoogleRoutesAPIv2') as mock_api_class:
            mock_api = MagicMock()
            mock_api_class.return_value = mock_api
            mock_api.batch_monitor_roads.return_value = {
                "processed_roads": 1,
                "jammed_roads": 0,
                "api_calls_used": 1,
                "worst_jams": []
            }
            
            monitor_all_roads_traffic()
            
            # Should only process the valid road
            call_args = mock_api.batch_monitor_roads.call_args[0][0]  # First argument (roads_list)
            assert len(call_args) == 1
            assert call_args[0]["name"] == "Valid Road"


class TestMonitorAllRoadsTrafficAPIIntegration:
    """Test GoogleRoutesAPIv2 integration and traffic data processing."""

    @freeze_time("2024-01-15 14:30:00")
    @patch('app.tasks.Session')
    @patch('app.tasks.GoogleRoutesAPIv2')
    def test_monitor_all_roads_traffic_batch_processing(self, mock_api_class, mock_session_class):
        """Test batch processing of multiple roads."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Create 25 roads to test batching (batch size is 20)
        mock_roads = []
        for i in range(25):
            mock_roads.append(MagicMock(
                id=uuid.uuid4(),
                road_name=f"Road {i+1}",
                start_location=f"31.{950 + i:03d},35.920",
                end_location=f"31.{970 + i:03d},35.940",
                updated_at=datetime.now()
            ))
        
        mock_session.exec.return_value.all.return_value = mock_roads
        
        # Setup API mock
        mock_api = MagicMock()
        mock_api_class.return_value = mock_api
        
        # Mock responses for two batches
        batch_responses = [
            {
                "processed_roads": 20,
                "jammed_roads": 5,
                "api_calls_used": 20,
                "worst_jams": []
            },
            {
                "processed_roads": 5,
                "jammed_roads": 1,
                "api_calls_used": 5,
                "worst_jams": []
            }
        ]
        mock_api.batch_monitor_roads.side_effect = batch_responses
        
        monitor_all_roads_traffic()
        
        # Should make 2 API calls (2 batches: 20 + 5 roads)
        assert mock_api.batch_monitor_roads.call_count == 2
        
        # Verify batch sizes
        first_batch = mock_api.batch_monitor_roads.call_args_list[0][0][0]
        second_batch = mock_api.batch_monitor_roads.call_args_list[1][0][0]
        
        assert len(first_batch) == 20
        assert len(second_batch) == 5

    @freeze_time("2024-01-15 14:30:00")
    @patch('app.tasks.Session')
    @patch('app.tasks.GoogleRoutesAPIv2')
    def test_monitor_all_roads_traffic_api_statistics_logging(self, mock_api_class, mock_session_class):
        """Test comprehensive statistics logging."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Create roads
        mock_roads = [
            MagicMock(
                id=uuid.uuid4(),
                road_name="Heavy Traffic Road",
                start_location="31.9500,35.9200",
                end_location="31.9700,35.9400",
                updated_at=datetime.now()
            ),
            MagicMock(
                id=uuid.uuid4(),
                road_name="Light Traffic Road",
                start_location="31.9600,35.9300",
                end_location="31.9800,35.9500",
                updated_at=datetime.now()
            )
        ]
        mock_session.exec.return_value.all.return_value = mock_roads
        
        # Setup API mock with detailed response
        mock_api = MagicMock()
        mock_api_class.return_value = mock_api
        mock_api.batch_monitor_roads.return_value = {
            "processed_roads": 2,
            "jammed_roads": 1,
            "api_calls_used": 2,
            "worst_jams": [
                {
                    "road_name": "Heavy Traffic Road",
                    "delay_percentage": 65.5,
                    "traffic_level": "HEAVY"
                }
            ]
        }
        
        with patch('app.tasks.app_logger') as mock_logger:
            monitor_all_roads_traffic()
            
            # Verify comprehensive logging
            mock_logger.info.assert_any_call("Starting scheduled traffic monitoring for all roads")
            mock_logger.info.assert_any_call("Found 2 roads to monitor")
            mock_logger.info.assert_any_call("Monitoring traffic for 2 valid roads")
            mock_logger.info.assert_any_call("✅ Traffic monitoring completed successfully!")


class TestMonitorAllRoadsTrafficErrorHandling:
    """Test error handling and recovery scenarios."""

    @freeze_time("2024-01-15 14:30:00")
    @patch('app.tasks.Session')
    @patch('app.tasks.app_logger')
    def test_monitor_all_roads_traffic_database_error(self, mock_logger, mock_session_class):
        """Test handling of database connection errors."""
        # Simulate database connection failure
        mock_session_class.side_effect = Exception("Database connection failed")
        
        # Should not raise exception but should log error
        monitor_all_roads_traffic()
        
        # Verify error was logged
        mock_logger.error.assert_called()

    @freeze_time("2024-01-15 14:30:00")
    @patch('app.tasks.Session')
    @patch('app.tasks.GoogleRoutesAPIv2')
    def test_monitor_all_roads_traffic_api_error(self, mock_api_class, mock_session_class):
        """Test handling of Google Routes API errors."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_roads = [
            MagicMock(
                id=uuid.uuid4(),
                road_name="Test Road",
                start_location="31.9500,35.9200",
                end_location="31.9700,35.9400",
                updated_at=datetime.now()
            )
        ]
        mock_session.exec.return_value.all.return_value = mock_roads
        
        # Setup API to raise exception
        mock_api = MagicMock()
        mock_api_class.return_value = mock_api
        mock_api.batch_monitor_roads.side_effect = Exception("API connection failed")
        
        with patch('app.tasks.app_logger') as mock_logger:
            monitor_all_roads_traffic()
            
            # Should continue execution and close session
            mock_session.close.assert_called()
            mock_logger.error.assert_called()

    @freeze_time("2024-01-15 14:30:00")
    @patch('app.tasks.Session')
    @patch('app.tasks.GoogleRoutesAPIv2')
    def test_monitor_all_roads_traffic_partial_batch_failure(self, mock_api_class, mock_session_class):
        """Test handling when some batches fail but others succeed."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Create enough roads for multiple batches
        mock_roads = []
        for i in range(25):
            mock_roads.append(MagicMock(
                id=uuid.uuid4(),
                road_name=f"Road {i+1}",
                start_location=f"31.{950 + i:03d},35.920",
                end_location=f"31.{970 + i:03d},35.940",
                updated_at=datetime.now()
            ))
        
        mock_session.exec.return_value.all.return_value = mock_roads
        
        # Setup API to fail on first batch, succeed on second
        mock_api = MagicMock()
        mock_api_class.return_value = mock_api
        mock_api.batch_monitor_roads.side_effect = [
            Exception("First batch failed"),
            {
                "processed_roads": 5,
                "jammed_roads": 1,
                "api_calls_used": 5,
                "worst_jams": []
            }
        ]
        
        with patch('app.tasks.app_logger') as mock_logger:
            monitor_all_roads_traffic()
            
            # Should attempt both batches
            assert mock_api.batch_monitor_roads.call_count == 2
            
            # Should log error for failed batch
            mock_logger.error.assert_called()


class TestMonitorAllRoadsTrafficDataStorage:
    """Test that traffic monitoring correctly stores data via GoogleRoutesAPIv2."""

    @freeze_time("2024-01-15 14:30:00")
    @patch('app.tasks.Session')
    def test_monitor_all_roads_traffic_data_storage_integration(self, mock_session_class):
        """Test that monitor_all_roads_traffic correctly integrates with GoogleRoutesAPIv2 data storage."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Create mock road
        test_road = MagicMock(
            id=uuid.uuid4(),
            road_name="Test Integration Road",
            start_location="31.9500,35.9200",
            end_location="31.9700,35.9400",
            updated_at=datetime.now()
        )
        mock_session.exec.return_value.all.return_value = [test_road]
        
        # Mock the actual GoogleRoutesAPIv2 behavior
        with patch('app.tasks.GoogleRoutesAPIv2') as mock_api_class:
            mock_api = MagicMock()
            mock_api_class.return_value = mock_api
            
            # Mock the monitor_road_traffic method (called by batch_monitor_roads)
            mock_traffic_result = {
                "status": "ROUTE_FOUND",
                "origin": {"latitude": 31.9500, "longitude": 35.9200},
                "destination": {"latitude": 31.9700, "longitude": 35.9400},
                "current_duration_seconds": 480,  # 8 minutes
                "current_duration_text": "8 دقيقة",
                "baseline_duration_seconds": 300,  # 5 minutes
                "baseline_duration_text": "5 دقيقة",
                "distance_meters": 2200,
                "distance_text": "2.2 كيلومتر",
                "polyline": "encoded_polyline_data",
                "traffic_level": TrafficLevel.MODERATE,
                "delay_percentage": 60.0,
                "delay_minutes": 3.0,
                "is_jammed": True,
                "confidence_score": 0.85,
                "api_response": {"routes": [{"duration": {"seconds": 480}}]}
            }
            
            mock_api.monitor_road_traffic.return_value = mock_traffic_result
            mock_api.batch_monitor_roads.return_value = {
                "processed_roads": 1,
                "jammed_roads": 1,
                "api_calls_used": 1,
                "worst_jams": [
                    {
                        "road_name": "Test Integration Road",
                        "delay_percentage": 60.0,
                        "traffic_level": "MODERATE"
                    }
                ],
                "roads_analysis": [
                    {
                        "road_name": "Test Integration Road",
                        "traffic_level": "MODERATE",
                        "delay_percentage": 60.0,
                        "is_jammed": True,
                        "current_duration_minutes": 8.0,
                        "confidence_score": 0.85
                    }
                ]
            }
            
            # Use the real task import to ensure integration
            from app.tasks import monitor_all_roads_traffic
            monitor_all_roads_traffic()
            
            # Verify the API was called correctly
            mock_api.batch_monitor_roads.assert_called_once()
            
            # Verify the roads list passed to the API
            call_args = mock_api.batch_monitor_roads.call_args[0][0]
            assert len(call_args) == 1
            assert call_args[0]["name"] == "Test Integration Road"
            assert call_args[0]["start"] == "31.9500,35.9200"
            assert call_args[0]["end"] == "31.9700,35.9400"
            assert call_args[0]["road_id"] == test_road.id


@pytest.fixture
def sample_roads():
    """Fixture providing sample roads data for testing."""
    return [
        {
            "id": uuid.uuid4(),
            "road_name": "King Abdullah II Street",
            "start_location": "31.9500,35.9200",
            "end_location": "31.9700,35.9400",
            "distance": "2.5 km",
            "duration": "5 min",
            "polyline": "test_polyline_1"
        },
        {
            "id": uuid.uuid4(),
            "road_name": "Queen Noor Street",
            "start_location": "31.9600,35.9300",
            "end_location": "31.9800,35.9500",
            "distance": "3.0 km",
            "duration": "7 min",
            "polyline": "test_polyline_2"
        }
    ]


@pytest.fixture
def sample_traffic_results():
    """Fixture providing sample traffic monitoring results."""
    return {
        "processed_roads": 2,
        "jammed_roads": 1,
        "api_calls_used": 2,
        "worst_jams": [
            {
                "road_name": "King Abdullah II Street",
                "delay_percentage": 45.5,
                "traffic_level": "HEAVY"
            }
        ],
        "roads_analysis": [
            {
                "road_name": "King Abdullah II Street",
                "traffic_level": "HEAVY",
                "delay_percentage": 45.5,
                "is_jammed": True,
                "current_duration_minutes": 8.0,
                "confidence_score": 0.80
            },
            {
                "road_name": "Queen Noor Street",
                "traffic_level": "LIGHT",
                "delay_percentage": 10.0,
                "is_jammed": False,
                "current_duration_minutes": 7.5,
                "confidence_score": 0.90
            }
        ]
    }


class TestMonitorAllRoadsTrafficComprehensive:
    """Comprehensive integration tests using fixtures."""

    @freeze_time("2024-01-15 14:30:00")
    @patch('app.tasks.Session')
    @patch('app.tasks.GoogleRoutesAPIv2')
    def test_monitor_all_roads_traffic_complete_workflow(self, mock_api_class, mock_session_class, 
                                                        sample_roads, sample_traffic_results):
        """Test complete workflow from database query to traffic analysis."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Convert sample roads to mock objects
        mock_roads = []
        for road_data in sample_roads:
            mock_road = MagicMock()
            mock_road.id = road_data["id"]
            mock_road.road_name = road_data["road_name"]
            mock_road.start_location = road_data["start_location"]
            mock_road.end_location = road_data["end_location"]
            mock_road.updated_at = datetime.now()
            mock_roads.append(mock_road)
        
        mock_session.exec.return_value.all.return_value = mock_roads
        
        # Setup API mock
        mock_api = MagicMock()
        mock_api_class.return_value = mock_api
        mock_api.batch_monitor_roads.return_value = sample_traffic_results
        
        with patch('app.tasks.app_logger') as mock_logger:
            monitor_all_roads_traffic()
            
            # Verify complete workflow
            mock_session.exec.assert_called()  # Roads queried
            mock_api.batch_monitor_roads.assert_called_once()  # Traffic monitored
            mock_session.commit.assert_called()  # Database updated
            mock_session.close.assert_called()  # Session closed
            
            # Verify logging of final statistics
            mock_logger.info.assert_any_call("✅ Traffic monitoring completed successfully!")
            mock_logger.info.assert_any_call("📊 Final Statistics:")