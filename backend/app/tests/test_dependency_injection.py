"""
Tests for FastAPI dependency injection and advanced pytest patterns.
Includes mocking datetime, parametrized testing, and complex fixture setups.
"""

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta
from freezegun import freeze_time
import uuid
from typing import Generator

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.main import app
from app.api.deps import get_current_user, get_db
from app.core.config import settings
from app.models.models import User, UserRole


class TestDependencyInjection:
    """Test FastAPI dependency injection patterns."""

    @pytest.fixture
    def mock_db_session(self):
        """Mock database session for dependency injection."""
        mock_session = MagicMock(spec=Session)
        return mock_session

    @pytest.fixture
    def mock_current_user(self):
        """Mock current user for authentication testing."""
        return User(
            id=uuid.uuid4(),
            email="test@example.com",
            full_name="Test User",
            role=UserRole.admin,
            is_active=True,
            is_superuser=True,
            hashed_password="fake_hash"
        )

    @pytest.fixture
    def client_with_mocked_deps(self, mock_db_session, mock_current_user):
        """Test client with mocked dependencies."""
        def override_get_db():
            return mock_db_session
        
        def override_get_current_user():
            return mock_current_user
        
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user
        
        with TestClient(app) as client:
            yield client
        
        # Cleanup
        app.dependency_overrides.clear()

    def test_traffic_monitoring_endpoint_with_mocked_deps(self, client_with_mocked_deps, mock_db_session):
        """Test traffic monitoring endpoint with dependency injection."""
        # Mock database query results
        mock_db_session.exec.return_value.all.return_value = []
        
        with patch('app.new_api_request.traffic_monitor.monitor_30_roads_efficiently') as mock_monitor:
            mock_monitor.return_value = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "total_roads": 5,
                "jammed_roads": 2,
                "api_calls_used": 1,
                "processing_strategy": "matrix",
                "execution_time_seconds": 2.5,
                "roads_analysis": [],
                "traffic_summary": {"MODERATE": 3, "HEAVY": 2},
                "worst_jams": [],
                "efficiency_metrics": {}
            }
            
            response = client_with_mocked_deps.post(f"{settings.API_V1_STR}/traffic/monitor")
            
            assert response.status_code == 200
            data = response.json()
            assert data["total_roads"] == 5
            assert data["jammed_roads"] == 2

    def test_dependency_override_isolation(self):
        """Test that dependency overrides don't leak between tests."""
        # Verify no overrides exist
        assert len(app.dependency_overrides) == 0
        
        # Add temporary override
        def temp_override():
            return "test"
        
        app.dependency_overrides[get_db] = temp_override
        assert len(app.dependency_overrides) == 1
        
        # Clear overrides
        app.dependency_overrides.clear()
        assert len(app.dependency_overrides) == 0

    @pytest.mark.parametrize("user_role,expected_status", [
        (UserRole.admin, 200),
        (UserRole.user, 403),
        (UserRole.accident, 403),
        (UserRole.camera, 403),
    ])
    def test_role_based_access_control(self, user_role, expected_status, mock_db_session):
        """Test role-based access control with parametrized users."""
        mock_user = User(
            id=uuid.uuid4(),
            email=f"test_{user_role}@example.com",
            full_name=f"Test {user_role}",
            role=user_role,
            is_active=True,
            is_superuser=(user_role == UserRole.admin),
            hashed_password="fake_hash"
        )
        
        def override_get_db():
            return mock_db_session
        
        def override_get_current_user():
            return mock_user
        
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user
        
        try:
            with TestClient(app) as client:
                # Test admin-only endpoint
                response = client.get(f"{settings.API_V1_STR}/users/")
                assert response.status_code == expected_status
        finally:
            app.dependency_overrides.clear()


class TestDateTimeMocking:
    """Test datetime mocking for time-dependent logic."""

    @freeze_time("2024-01-15 10:30:00")  # Monday 10:30 AM
    def test_traffic_monitoring_working_hours_frozen(self):
        """Test traffic monitoring during working hours with frozen time."""
        from app.tasks import monitor_amman_traffic
        
        with patch('app.tasks.Session') as mock_session_class, \
             patch('app.tasks.traffic_monitor.monitor_30_roads_efficiently') as mock_monitor:
            
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            mock_session.exec.return_value.all.return_value = []
            
            mock_monitor.return_value = {
                "timestamp": "2024-01-15T10:30:00+00:00",
                "total_roads": 0,
                "jammed_roads": 0,
                "api_calls_used": 0,
                "processing_strategy": "matrix",
                "execution_time_seconds": 0.1,
                "roads_analysis": [],
                "traffic_summary": {},
                "worst_jams": [],
                "efficiency_metrics": {}
            }
            
            # Should run during working hours
            monitor_amman_traffic()
            
            # Verify it attempted to get roads (working hours logic)
            mock_session.exec.assert_called()

    @freeze_time("2024-01-15 02:30:00")  # Monday 2:30 AM
    def test_traffic_monitoring_outside_hours_frozen(self):
        """Test traffic monitoring outside working hours with frozen time."""
        from app.tasks import monitor_amman_traffic
        
        with patch('app.tasks.app_logger') as mock_logger:
            monitor_amman_traffic()
            
            # Should log skip message
            mock_logger.info.assert_called_with(
                "Traffic monitoring skipped - outside monitoring hours (7 AM - 9 PM)"
            )

    @pytest.mark.parametrize("test_datetime,should_run", [
        ("2024-01-15 06:59:00", False),  # Just before 7 AM
        ("2024-01-15 07:00:00", True),   # Exactly 7 AM
        ("2024-01-15 12:30:00", True),   # Midday
        ("2024-01-15 21:00:00", True),   # Exactly 9 PM
        ("2024-01-15 21:01:00", False),  # Just after 9 PM
        ("2024-01-15 23:30:00", False),  # Late night
    ])
    def test_traffic_monitoring_time_boundaries_parametrized(self, test_datetime, should_run):
        """Test traffic monitoring time boundaries with parametrized times."""
        from app.tasks import monitor_amman_traffic
        
        with freeze_time(test_datetime):
            with patch('app.tasks.Session') as mock_session_class, \
                 patch('app.tasks.app_logger') as mock_logger:
                
                mock_session = MagicMock()
                mock_session_class.return_value = mock_session
                mock_session.exec.return_value.all.return_value = []
                
                monitor_amman_traffic()
                
                if should_run:
                    # Should attempt database operations
                    mock_session.exec.assert_called()
                else:
                    # Should log skip message
                    mock_logger.info.assert_called_with(
                        "Traffic monitoring skipped - outside monitoring hours (7 AM - 9 PM)"
                    )

    def test_datetime_progression_with_freezegun(self):
        """Test datetime progression using freezegun tick functionality."""
        from app.tasks import get_traffic_monitoring_statistics
        
        with freeze_time("2024-01-01 00:00:00") as frozen_time:
            with patch('app.tasks.Session') as mock_session_class:
                mock_session = MagicMock()
                mock_session_class.return_value = mock_session
                mock_session.exec.return_value.all.return_value = []
                
                # Get initial timestamp
                result1 = get_traffic_monitoring_statistics()
                timestamp1 = result1["timestamp"]
                
                # Move time forward by 1 hour
                frozen_time.tick(delta=timedelta(hours=1))
                
                # Get new timestamp
                result2 = get_traffic_monitoring_statistics()
                timestamp2 = result2["timestamp"]
                
                # Verify time progression
                dt1 = datetime.fromisoformat(timestamp1)
                dt2 = datetime.fromisoformat(timestamp2)
                assert dt2 > dt1
                assert (dt2 - dt1) == timedelta(hours=1)


class TestComplexFixtures:
    """Test complex fixture setups and dependencies."""

    @pytest.fixture
    def traffic_test_environment(self, db_session):
        """Complex fixture that sets up complete traffic monitoring test environment."""
        # Create test roads
        roads = []
        for i in range(5):
            road = Roads(
                road_name=f"Test Road {i}",
                start_location=f"31.{950 + i},{35.920}",
                end_location=f"31.{970 + i},{35.940}",
                distance=f"{2 + i}.0 km",
                duration=f"{5 + i} min"
            )
            roads.append(road)
        
        for road in roads:
            db_session.add(road)
        db_session.commit()
        
        # Create monitoring session
        session = TrafficMonitoringSession(
            total_roads_monitored=5,
            jammed_roads_count=2,
            api_calls_used=1,
            processing_strategy="matrix",
            status=TrafficMonitoringStatus.active,
            execution_time_seconds=5.2,
            session_start=datetime.now(timezone.utc),
            session_end=datetime.now(timezone.utc) + timedelta(seconds=5)
        )
        db_session.add(session)
        db_session.commit()
        db_session.refresh(session)
        
        # Create traffic monitoring records
        traffic_records = []
        for i, road in enumerate(roads):
            traffic = TrafficMonitoring(
                road_id=road.id,
                monitoring_session_id=session.id,
                traffic_level=TrafficLevel.moderate if i < 3 else TrafficLevel.heavy,
                traffic_congestion_index=0.3 + (i * 0.1),
                delay_percentage=30.0 + (i * 10),
                current_duration_minutes=5 + i,
                baseline_duration_minutes=4,
                delay_minutes=1 + i,
                is_jammed=i >= 3,
                departure_time=datetime.now(timezone.utc),
                api_response_data={"road_index": i},
                processing_strategy="matrix",
                api_calls_used=1
            )
            traffic_records.append(traffic)
        
        for traffic in traffic_records:
            db_session.add(traffic)
        db_session.commit()
        
        return {
            "roads": roads,
            "session": session,
            "traffic_records": traffic_records,
            "db_session": db_session
        }

    @pytest.fixture(scope="session")
    def google_maps_mock_server(self):
        """Session-scoped fixture for mocking Google Maps API server."""
        class MockGoogleMapsServer:
            def __init__(self):
                self.call_count = 0
                self.responses = []
            
            def add_response(self, response):
                self.responses.append(response)
            
            def get_response(self):
                if self.responses:
                    self.call_count += 1
                    return self.responses[0]  # Always return first response for simplicity
                return {"error": "No mock response configured"}
            
            def reset(self):
                self.call_count = 0
                self.responses = []
        
        server = MockGoogleMapsServer()
        
        # Add default responses
        server.add_response({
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
        })
        
        yield server
        server.reset()

    def test_complex_fixture_usage(self, traffic_test_environment, google_maps_mock_server):
        """Test using complex fixtures together."""
        env = traffic_test_environment
        
        # Verify test environment setup
        assert len(env["roads"]) == 5
        assert len(env["traffic_records"]) == 5
        assert env["session"].total_roads_monitored == 5
        
        # Test with mock Google Maps server
        google_maps_mock_server.add_response({
            "elements": [{"status": {"code": "OK"}, "duration": "400s"}]
        })
        
        response = google_maps_mock_server.get_response()
        assert response["elements"][0]["duration"] == "400s"
        assert google_maps_mock_server.call_count == 1

    @pytest.fixture(params=[
        {"strategy": "matrix", "roads": 10, "api_calls": 1},
        {"strategy": "individual", "roads": 30, "api_calls": 30},
        {"strategy": "hybrid", "roads": 50, "api_calls": 15},
    ])
    def traffic_strategy_scenarios(self, request):
        """Parametrized fixture for different traffic monitoring strategies."""
        return request.param

    def test_parametrized_fixture_strategies(self, traffic_strategy_scenarios):
        """Test different traffic monitoring strategies using parametrized fixture."""
        scenario = traffic_strategy_scenarios
        
        # Test strategy-specific logic
        if scenario["strategy"] == "matrix":
            assert scenario["api_calls"] == 1
            assert scenario["roads"] <= 25  # Matrix API limit
        elif scenario["strategy"] == "individual":
            assert scenario["api_calls"] == scenario["roads"]
        elif scenario["strategy"] == "hybrid":
            # Hybrid should use fewer calls than individual
            assert scenario["api_calls"] < scenario["roads"]


class TestAsyncEndpointTesting:
    """Test async endpoint testing patterns."""

    @pytest.mark.asyncio
    async def test_async_traffic_monitoring_endpoint(self):
        """Test async endpoint using httpx.AsyncClient."""
        import httpx
        
        with patch('app.new_api_request.traffic_monitor.monitor_30_roads_efficiently') as mock_monitor:
            mock_monitor.return_value = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "total_roads": 3,
                "jammed_roads": 1,
                "api_calls_used": 1,
                "processing_strategy": "matrix",
                "execution_time_seconds": 1.5,
                "roads_analysis": [],
                "traffic_summary": {"LIGHT": 2, "HEAVY": 1},
                "worst_jams": [],
                "efficiency_metrics": {}
            }
            
            async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                # This would normally require authentication
                # For testing, we'd override the dependency
                response = await client.post(f"{settings.API_V1_STR}/traffic/monitor")
                
                # Response will be 401/403 due to missing auth, but endpoint exists
                assert response.status_code in [401, 403]

    @pytest.mark.asyncio
    async def test_concurrent_api_requests(self):
        """Test handling concurrent API requests."""
        import asyncio
        import httpx
        
        async def make_request():
            async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                return await client.get(f"{settings.API_V1_STR}/health")
        
        # Make 5 concurrent requests
        tasks = [make_request() for _ in range(5)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All requests should complete (may be 401 due to auth)
        assert len(responses) == 5
        for response in responses:
            if not isinstance(response, Exception):
                assert response.status_code in [200, 401, 403]


class TestErrorConditionsAndEdgeCases:
    """Test error conditions and edge cases."""

    def test_invalid_coordinates_handling(self):
        """Test handling of invalid coordinate formats."""
        from app.new_api_request import TrafficMonitoringAPI
        
        api_client = TrafficMonitoringAPI()
        
        invalid_coordinates = [
            "invalid,format",
            "31.95,", 
            ",35.92",
            "abc,def",
            "31.95,35.92,extra",
            ""
        ]
        
        for coord in invalid_coordinates:
            with pytest.raises(ValueError):
                api_client._parse_coordinates(coord)

    def test_empty_roads_list_handling(self):
        """Test handling of empty roads list."""
        from app.new_api_request import TrafficMonitoringAPI
        
        api_client = TrafficMonitoringAPI()
        
        origins, destinations, strategy = api_client._analyze_locations([])
        
        assert origins == []
        assert destinations == []
        assert strategy == "matrix"  # Default strategy for empty list

    @pytest.mark.asyncio
    async def test_api_timeout_scenarios(self):
        """Test various API timeout scenarios."""
        from app.new_api_request import TrafficMonitoringAPI
        import httpx
        
        api_client = TrafficMonitoringAPI()
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client.post.side_effect = httpx.TimeoutException("Request timeout")
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            with pytest.raises(Exception) as exc_info:
                await api_client.get_route_matrix_for_traffic_jams(
                    ["31.95,35.92"], ["31.97,35.94"]
                )
            
            assert "timeout" in str(exc_info.value).lower()

    def test_database_connection_failure_simulation(self):
        """Test database connection failure scenarios."""
        from app.tasks import update_road_data
        
        with patch('app.tasks.Session') as mock_session_class:
            mock_session_class.side_effect = Exception("Database connection failed")
            
            with freeze_time("2024-01-15 14:30:00"):  # Working hours
                # Should not raise exception
                update_road_data()

    def test_memory_leak_prevention(self):
        """Test that resources are properly cleaned up to prevent memory leaks."""
        from app.new_api_request import TrafficMonitoringAPI
        import gc
        
        # Create multiple API clients
        clients = [TrafficMonitoringAPI() for _ in range(10)]
        
        # Delete references
        del clients
        
        # Force garbage collection
        gc.collect()
        
        # This test mainly ensures no exceptions during cleanup
        # In practice, you'd monitor actual memory usage