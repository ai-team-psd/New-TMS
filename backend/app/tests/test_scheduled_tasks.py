"""
Tests for scheduled background tasks including traffic monitoring and ANPR data sync.
"""

import pytest
from unittest.mock import patch, MagicMock, call
from datetime import datetime, timedelta
from freezegun import freeze_time
import uuid

from app.tasks import (
    update_road_data, 
    monitor_amman_traffic,
    sync_anpr_minutely_data,
    _count_and_store,
    get_traffic_monitoring_statistics
)
from app.models.models import (
    Roads, 
    TrafficMonitoring, 
    TrafficMonitoringSession,
    TrafficLevel,
    TrafficMonitoringStatus,
    ANPRMinutely
)


class TestScheduledTrafficMonitoring:
    """Test scheduled traffic monitoring tasks."""

    @freeze_time("2024-01-15 10:30:00")  # Monday 10:30 AM (working hours)
    @patch('app.tasks.Session')
    @patch('app.tasks.traffic_monitor.monitor_30_roads_efficiently')
    def test_monitor_amman_traffic_working_hours(self, mock_monitor, mock_session_class):
        """Test traffic monitoring during working hours."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Mock database roads
        mock_roads = [
            MagicMock(
                id=uuid.uuid4(),
                road_name="King Abdullah II Street",
                start_location="31.9500,35.9200",
                end_location="31.9700,35.9400"
            )
        ]
        mock_session.exec.return_value.all.return_value = mock_roads
        
        # Mock traffic monitoring response
        mock_traffic_result = {
            "timestamp": "2024-01-15T10:30:00+00:00",
            "monitoring_session_id": str(uuid.uuid4()),
            "total_roads": 1,
            "jammed_roads": 1,
            "api_calls_used": 1,
            "processing_strategy": "matrix",
            "execution_time_seconds": 2.5,
            "traffic_summary": {"HEAVY": 1},
            "efficiency_metrics": {"matrix_elements_used": 1},
            "worst_jams": [
                {
                    "road_name": "King Abdullah II Street",
                    "delay_percentage": 85.5,
                    "traffic_level": "HEAVY"
                }
            ],
            "roads_analysis": [
                {
                    "road_name": "King Abdullah II Street",
                    "traffic_level": "HEAVY",
                    "traffic_congestion_index": 0.855,
                    "delay_percentage": 85.5,
                    "is_jammed": True,
                    "current_duration_minutes": 8,
                    "baseline_duration_minutes": 4,
                    "delay_minutes": 4,
                    "start_location": "31.9500,35.9200",
                    "end_location": "31.9700,35.9400",
                    "api_status": "OK",
                    "traffic_condition": "HEAVY_TRAFFIC",
                    "confidence_score": 1.0
                }
            ]
        }
        mock_monitor.return_value = mock_traffic_result
        
        # Execute function
        monitor_amman_traffic()
        
        # Verify traffic monitoring was called
        mock_monitor.assert_called_once()
        
        # Verify session and traffic record creation
        assert mock_session.add.call_count >= 2  # Session + Traffic record + API usage
        mock_session.commit.assert_called()

    @freeze_time("2024-01-15 02:30:00")  # 2:30 AM (outside working hours)
    @patch('app.tasks.app_logger')
    def test_monitor_amman_traffic_outside_hours(self, mock_logger):
        """Test traffic monitoring skipped outside working hours."""
        monitor_amman_traffic()
        
        mock_logger.info.assert_called_with(
            "Traffic monitoring skipped - outside monitoring hours (7 AM - 9 PM)"
        )

    @patch('app.tasks.Session')
    @patch('app.tasks.traffic_monitor.monitor_30_roads_efficiently')
    def test_monitor_amman_traffic_error_handling(self, mock_monitor, mock_session_class):
        """Test error handling in traffic monitoring."""
        with freeze_time("2024-01-15 10:30:00"):
            # Setup mocks
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            mock_session.exec.return_value.all.return_value = []
            
            # Simulate API error
            mock_monitor.side_effect = Exception("API connection failed")
            
            # Should not raise exception
            monitor_amman_traffic()
            
            # Verify error was logged
            mock_session.close.assert_called()

    @pytest.mark.parametrize("hour,should_run", [
        (6, False),   # 6 AM - too early
        (7, True),    # 7 AM - start of monitoring
        (12, True),   # 12 PM - peak hours
        (21, True),   # 9 PM - end of monitoring
        (22, False),  # 10 PM - too late
    ])
    def test_monitor_amman_traffic_time_boundaries(self, hour, should_run):
        """Test traffic monitoring time boundaries."""
        with freeze_time(f"2024-01-15 {hour:02d}:30:00"):
            with patch('app.tasks.Session') as mock_session_class, \
                 patch('app.tasks.traffic_monitor.monitor_30_roads_efficiently') as mock_monitor, \
                 patch('app.tasks.app_logger') as mock_logger:
                
                mock_session = MagicMock()
                mock_session_class.return_value = mock_session
                mock_session.exec.return_value.all.return_value = []
                
                monitor_amman_traffic()
                
                if should_run:
                    # Should attempt to get roads
                    mock_session.exec.assert_called()
                else:
                    # Should log skip message
                    mock_logger.info.assert_called_with(
                        "Traffic monitoring skipped - outside monitoring hours (7 AM - 9 PM)"
                    )


class TestScheduledRoadUpdates:
    """Test scheduled road data updates."""

    @pytest.mark.skip(reason="Matrix API functionality has been removed from the project")
    @freeze_time("2024-01-15 14:30:00")  # 2:30 PM (working hours)
    @patch('app.tasks.Session')
    # @patch('app.tasks.get_route_matrix_for_roads')  # Matrix API removed
    def test_update_road_data_working_hours(self, mock_session_class):
        """Test road data updates during working hours."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Mock database roads
        mock_roads = [
            MagicMock(
                id=uuid.uuid4(),
                road_name="Test Road",
                start_location="31.9500,35.9200",
                end_location="31.9700,35.9400",
                duration="5 min",
                distance="2.0 km"
            )
        ]
        mock_session.exec.return_value.all.return_value = mock_roads
        
        # Mock API response
        mock_api.return_value = {
            "matrix_results": [
                {
                    "origin_address": "(31.950000, 35.920000)",
                    "destination_address": "(31.970000, 35.940000)",
                    "condition": "ROUTE_EXISTS",
                    "distance": {"text": "2.2 km", "meters": 2200},
                    "duration": {"text": "6 min", "seconds": 360},
                    "duration_in_traffic": {"text": "7 min", "seconds": 420},
                    "polyline": "test_polyline"
                }
            ],
            "request_info": {"location_type": "coordinates"}
        }
        
        # Execute function
        update_road_data()
        
        # Verify API was called
        mock_api.assert_called()
        
        # Verify database operations
        mock_session.add.assert_called()
        mock_session.commit.assert_called()

    @freeze_time("2024-01-15 02:30:00")  # 2:30 AM (outside working hours)
    @patch('app.tasks.app_logger')
    def test_update_road_data_outside_hours(self, mock_logger):
        """Test road data updates skipped outside working hours."""
        update_road_data()
        
        mock_logger.info.assert_called_with(
            "Road updates skipped - outside working hours (8 AM - 8 PM)"
        )

    @pytest.mark.skip(reason="Matrix API functionality has been removed from the project")
    @patch('app.tasks.Session')
    # @patch('app.tasks.get_route_matrix_for_roads')  # Matrix API removed
    def test_update_road_data_batch_processing(self, mock_session_class):
        """Test batch processing logic for road updates."""
        with freeze_time("2024-01-15 14:30:00"):
            # Setup mocks
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            
            # Create 30 roads to test batching
            mock_roads = [
                MagicMock(
                    id=uuid.uuid4(),
                    road_name=f"Road {i}",
                    start_location=f"31.{950 + i},{35.920}",
                    end_location=f"31.{970 + i},{35.940}",
                    duration="5 min",
                    distance="2.0 km"
                )
                for i in range(30)
            ]
            mock_session.exec.return_value.all.return_value = mock_roads
            
            # Mock API response
            mock_api.return_value = {
                "matrix_results": [
                    {
                        "condition": "ROUTE_EXISTS",
                        "distance": {"text": "2.0 km"},
                        "duration": {"text": "5 min"},
                        "duration_in_traffic": {"text": "6 min"}
                    }
                ] * 25,  # Batch size
                "request_info": {"location_type": "coordinates"}
            }
            
            update_road_data()
            
            # Should make multiple API calls due to batching
            assert mock_api.call_count >= 2  # At least 2 batches for 30 roads


class TestANPRDataSync:
    """Test ANPR data synchronization tasks."""

    @patch('app.tasks.MongoClient')
    @patch('app.tasks.Session')
    @patch('app.tasks.check_mongo_connectivity')
    @patch('app.tasks.get_mongo_collections_info')
    def test_sync_anpr_minutely_data_success(self, mock_mongo_info, mock_connectivity, 
                                           mock_session_class, mock_mongo_client):
        """Test successful ANPR minutely data sync."""
        # Setup mocks
        mock_connectivity.return_value = (True, "Connected")
        mock_mongo_info.return_value = {
            "camera_collections": [1, 2, 3],
            "total_collections": 3
        }
        
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        mock_session.exec.return_value.first.return_value = None  # No previous records
        
        # Mock MongoDB
        mock_client = MagicMock()
        mock_db = MagicMock()
        mock_client.__getitem__.return_value = mock_db
        mock_db.__getitem__.return_value.count_documents.return_value = 5
        mock_mongo_client.return_value = mock_client
        
        # Execute function
        result = sync_anpr_minutely_data(lookback_hours=1)
        
        # Verify success
        assert result["status"] == "success"
        assert result["cameras_processed"] == 3
        assert result["total_records_processed"] > 0
        
        # Verify database operations
        mock_session.add.assert_called()
        mock_session.commit.assert_called()

    @patch('app.tasks.check_mongo_connectivity')
    def test_sync_anpr_minutely_data_mongo_connection_failure(self, mock_connectivity):
        """Test ANPR sync when MongoDB connection fails."""
        mock_connectivity.return_value = (False, "Connection failed")
        
        result = sync_anpr_minutely_data()
        
        assert result["status"] == "failed"
        assert not result["mongodb_connected"]
        assert "Connection failed" in result["errors"][0]

    @patch('app.tasks.MongoClient')
    @patch('app.tasks.Session')
    @patch('app.tasks.check_mongo_connectivity')
    @patch('app.tasks.get_mongo_collections_info')
    def test_sync_anpr_minutely_data_with_existing_records(self, mock_mongo_info, mock_connectivity,
                                                         mock_session_class, mock_mongo_client):
        """Test ANPR sync with existing records (resume functionality)."""
        # Setup mocks
        mock_connectivity.return_value = (True, "Connected")
        mock_mongo_info.return_value = {"camera_collections": [1]}
        
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Mock existing record
        existing_record = MagicMock()
        existing_record.created_at = datetime.now() - timedelta(minutes=30)
        mock_session.exec.return_value.first.return_value = existing_record
        
        mock_client = MagicMock()
        mock_db = MagicMock()
        mock_client.__getitem__.return_value = mock_db
        mock_db.__getitem__.return_value.count_documents.return_value = 3
        mock_mongo_client.return_value = mock_client
        
        result = sync_anpr_minutely_data(lookback_hours=1)
        
        assert result["status"] == "success"
        assert result["last_sync_time"] == existing_record.created_at


class TestTimeDependentTasks:
    """Test time-dependent task logic."""

    @pytest.mark.parametrize("test_time,interval,expected_calls", [
        ("2024-01-15 08:00:00", "minute", 1),
        ("2024-01-15 09:00:00", "hour", 1),
        ("2024-01-15 00:00:00", "day", 1),
    ])
    @patch('app.tasks.MongoClient')
    @patch('app.tasks.Session')
    def test_count_and_store_intervals(self, mock_session_class, mock_mongo_client,
                                     test_time, interval, expected_calls):
        """Test _count_and_store with different time intervals."""
        with freeze_time(test_time):
            # Setup mocks
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            
            mock_client = MagicMock()
            mock_db = MagicMock()
            mock_client.__getitem__.return_value = mock_db
            mock_db.list_collection_names.return_value = ["1", "2", "invalid_name"]
            mock_db.__getitem__.return_value.count_documents.return_value = 10
            mock_mongo_client.return_value = mock_client
            
            # Execute function
            _count_and_store(timedelta(hours=1), interval)
            
            # Verify database operations
            assert mock_session.add.call_count >= expected_calls
            mock_session.commit.assert_called()

    def test_get_traffic_monitoring_statistics(self):
        """Test traffic monitoring statistics calculation."""
        with patch('app.tasks.Session') as mock_session_class:
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            
            # Mock sessions data
            mock_sessions = [
                MagicMock(
                    api_calls_used=5,
                    total_roads_monitored=30,
                    jammed_roads_count=8,
                    execution_time_seconds=15.5,
                    status=TrafficMonitoringStatus.active,
                    traffic_summary={"HEAVY": 8, "MODERATE": 12, "LIGHT": 10},
                    session_start=datetime(2024, 1, 15, 10, 30),
                    worst_jams=[{"road_name": "Test Road", "delay_percentage": 85.5}]
                )
            ]
            
            # Configure mock queries
            mock_session.exec.return_value.all.side_effect = [mock_sessions, []]  # sessions, api_usage
            
            result = get_traffic_monitoring_statistics()
            
            assert "monitoring_statistics" in result
            assert "api_usage" in result
            assert "traffic_patterns" in result
            assert result["monitoring_statistics"]["total_sessions"] == 1
            assert result["api_usage"]["total_calls_this_month"] == 5


class TestTaskErrorHandling:
    """Test error handling and recovery in scheduled tasks."""

    @patch('app.tasks.Session')
    def test_task_database_connection_failure(self, mock_session_class):
        """Test task behavior when database connection fails."""
        mock_session_class.side_effect = Exception("Database connection failed")
        
        with freeze_time("2024-01-15 14:30:00"):
            # Should not raise exception
            update_road_data()

    @pytest.mark.skip(reason="Matrix API functionality has been removed from the project")
    @patch('app.tasks.Session')
    # @patch('app.tasks.get_route_matrix_for_roads')  # Matrix API removed
    def test_task_partial_api_failure(self, mock_session_class):
        """Test task behavior with partial API failures."""
        with freeze_time("2024-01-15 14:30:00"):
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            
            # Mock roads
            mock_roads = [MagicMock(road_name=f"Road {i}") for i in range(3)]
            mock_session.exec.return_value.all.return_value = mock_roads
            
            # First call succeeds, second fails
            mock_api.side_effect = [
                {"matrix_results": [{"condition": "ROUTE_EXISTS"}]},
                Exception("API error"),
                {"matrix_results": [{"condition": "ROUTE_EXISTS"}]}
            ]
            
            # Should handle errors gracefully
            update_road_data()
            
            # Should continue processing despite errors
            assert mock_api.call_count >= 2

    @freeze_time("2024-01-15 10:30:00")
    @patch('app.tasks.Session')
    @patch('app.tasks.traffic_monitor.monitor_30_roads_efficiently')
    def test_traffic_monitoring_session_error_update(self, mock_monitor, mock_session_class):
        """Test traffic monitoring session error status update."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        mock_session.exec.return_value.all.return_value = []
        
        # Simulate monitoring error
        mock_monitor.side_effect = Exception("Traffic monitoring failed")
        
        monitor_amman_traffic()
        
        # Should close session properly
        mock_session.close.assert_called()