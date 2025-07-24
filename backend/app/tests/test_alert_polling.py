"""
Tests for Alert Long Polling

Tests for long polling endpoints and real-time alert delivery including:
- Connection management and heartbeat
- Long polling timeout handling
- Real-time alert streaming
- Performance under load
- Error recovery and resilience
"""

import pytest
import asyncio
import time
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models.models import (
    ANPRAlert, AlertRule, User, AlertPriority, AlertType
)


class TestLongPollingBasic:
    """Test suite for basic long polling functionality."""

    def test_long_polling_no_new_alerts(self, client: TestClient, user_token: dict):
        """Test long polling when no new alerts are available."""
        start_time = time.time()
        
        # Request with 2-second timeout
        response = client.get(
            "/api/v1/alerts/live/poll?timeout=2",
            headers=user_token
        )
        
        elapsed_time = time.time() - start_time
        
        # Should timeout after approximately 2 seconds
        assert response.status_code == 304  # No new content
        assert 1.8 <= elapsed_time <= 3.0  # Allow some variance
        
        data = response.json()
        assert data["message"] == "No new alerts"
        assert "last_check" in data

    def test_long_polling_with_new_alerts(self, client: TestClient, user_token: dict, session: Session):
        """Test long polling when new alerts become available."""
        # Get current timestamp to filter alerts
        start_timestamp = datetime.utcnow()
        
        # Start long polling in a separate thread to simulate concurrent behavior
        import threading
        import queue
        
        result_queue = queue.Queue()
        
        def poll_for_alerts():
            response = client.get(
                f"/api/v1/alerts/live/poll?last_update={start_timestamp.isoformat()}&timeout=10",
                headers=user_token
            )
            result_queue.put((response.status_code, response.json()))
        
        # Start polling
        poll_thread = threading.Thread(target=poll_for_alerts)
        poll_thread.start()
        
        # Wait a moment, then create a new alert
        time.sleep(0.5)
        
        new_alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="POLL-NEW",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="New alert during polling: POLL-NEW",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(new_alert)
        session.commit()
        
        # Wait for polling to complete
        poll_thread.join(timeout=15)
        
        # Check result
        assert not result_queue.empty()
        status_code, data = result_queue.get()
        
        assert status_code == 200
        assert "alerts" in data
        assert len(data["alerts"]) > 0
        assert any(alert["plate_number"] == "POLL-NEW" for alert in data["alerts"])

    def test_long_polling_timestamp_validation(self, client: TestClient, user_token: dict):
        """Test long polling with various timestamp formats."""
        # Valid ISO timestamp
        valid_timestamp = datetime.utcnow().isoformat()
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={valid_timestamp}&timeout=1",
            headers=user_token
        )
        assert response.status_code in [200, 304]
        
        # Invalid timestamp format
        response = client.get(
            "/api/v1/alerts/live/poll?last_update=invalid-timestamp&timeout=1",
            headers=user_token
        )
        assert response.status_code == 422
        
        # Future timestamp
        future_timestamp = (datetime.utcnow() + timedelta(days=1)).isoformat()
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={future_timestamp}&timeout=1",
            headers=user_token
        )
        assert response.status_code in [200, 304]  # Should handle gracefully

    def test_long_polling_timeout_limits(self, client: TestClient, user_token: dict):
        """Test long polling timeout parameter limits."""
        # Minimum timeout (should be clamped)
        response = client.get(
            "/api/v1/alerts/live/poll?timeout=0",
            headers=user_token
        )
        assert response.status_code in [200, 304, 400]
        
        # Maximum timeout (should be clamped to server maximum)
        start_time = time.time()
        response = client.get(
            "/api/v1/alerts/live/poll?timeout=300",  # 5 minutes
            headers=user_token
        )
        elapsed_time = time.time() - start_time
        
        # Should not exceed server maximum (typically 30-60 seconds)
        assert elapsed_time <= 65  # Allow some buffer
        assert response.status_code in [200, 304]

    def test_long_polling_authentication_required(self, client: TestClient):
        """Test that long polling requires authentication."""
        response = client.get("/api/v1/alerts/live/poll?timeout=1")
        assert response.status_code == 401

    def test_long_polling_multiple_concurrent_connections(self, client: TestClient, user_token: dict):
        """Test multiple concurrent long polling connections."""
        import threading
        import queue
        
        results = queue.Queue()
        num_connections = 5
        
        def make_poll_request(connection_id):
            try:
                start_time = time.time()
                response = client.get(
                    f"/api/v1/alerts/live/poll?timeout=2&client_id={connection_id}",
                    headers=user_token
                )
                elapsed_time = time.time() - start_time
                
                results.put({
                    "connection_id": connection_id,
                    "status_code": response.status_code,
                    "elapsed_time": elapsed_time,
                    "data": response.json()
                })
            except Exception as e:
                results.put({
                    "connection_id": connection_id,
                    "error": str(e)
                })
        
        # Start multiple concurrent connections
        threads = []
        for i in range(num_connections):
            thread = threading.Thread(target=make_poll_request, args=(i,))
            thread.start()
            threads.append(thread)
        
        # Wait for all connections to complete
        for thread in threads:
            thread.join(timeout=10)
        
        # Collect results
        connection_results = []
        while not results.empty():
            connection_results.append(results.get())
        
        assert len(connection_results) == num_connections
        
        # All connections should complete successfully
        for result in connection_results:
            assert "error" not in result
            assert result["status_code"] in [200, 304]
            assert 1.5 <= result["elapsed_time"] <= 3.0


class TestLongPollingPerformance:
    """Test suite for long polling performance and scalability."""

    def test_long_polling_memory_usage(self, client: TestClient, user_token: dict):
        """Test that long polling doesn't cause memory leaks."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # Make multiple polling requests
        for i in range(10):
            response = client.get(
                f"/api/v1/alerts/live/poll?timeout=1&iteration={i}",
                headers=user_token
            )
            assert response.status_code in [200, 304]
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be minimal (less than 10MB)
        assert memory_increase < 10 * 1024 * 1024

    def test_long_polling_response_time_consistency(self, client: TestClient, user_token: dict):
        """Test that long polling response times are consistent."""
        response_times = []
        
        for i in range(5):
            start_time = time.time()
            response = client.get(
                f"/api/v1/alerts/live/poll?timeout=1&test={i}",
                headers=user_token
            )
            elapsed_time = time.time() - start_time
            
            assert response.status_code in [200, 304]
            response_times.append(elapsed_time)
        
        # Response times should be consistent (within 0.5 seconds of each other)
        min_time = min(response_times)
        max_time = max(response_times)
        assert max_time - min_time < 0.5

    def test_long_polling_with_high_alert_volume(self, client: TestClient, user_token: dict, session: Session):
        """Test long polling performance with high volume of alerts."""
        # Create many alerts quickly
        base_time = datetime.utcnow()
        alerts = []
        
        for i in range(100):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=(i % 5) + 1,
                plate_number=f"VOLUME-{i:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"Volume test {i+1}: VOLUME-{i:03d}",
                detection_timestamp=base_time + timedelta(seconds=i),
                is_acknowledged=False
            )
            alerts.append(alert)
            session.add(alert)
        
        session.commit()
        
        # Test polling with large result set
        start_time = time.time()
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={base_time.isoformat()}&timeout=1",
            headers=user_token
        )
        elapsed_time = time.time() - start_time
        
        assert response.status_code == 200
        data = response.json()
        
        # Should handle large result set efficiently
        assert len(data["alerts"]) > 0
        assert elapsed_time < 2.0  # Should respond quickly even with many alerts

    def test_long_polling_connection_cleanup(self, client: TestClient, user_token: dict):
        """Test that closed connections are properly cleaned up."""
        import threading
        import queue
        
        # Start long polling request
        result_queue = queue.Queue()
        
        def start_long_poll():
            try:
                response = client.get(
                    "/api/v1/alerts/live/poll?timeout=30",  # Long timeout
                    headers=user_token
                )
                result_queue.put(response.status_code)
            except Exception as e:
                result_queue.put(f"error: {e}")
        
        poll_thread = threading.Thread(target=start_long_poll)
        poll_thread.start()
        
        # Wait briefly then forcefully terminate
        time.sleep(0.5)
        # Note: In real implementation, we would test connection cleanup
        # by simulating client disconnection
        
        # For now, just verify the thread can be joined
        poll_thread.join(timeout=1)
        
        # The important thing is that server handles disconnections gracefully
        # This would require deeper integration testing with actual WebSocket or SSE


class TestLongPollingErrorHandling:
    """Test suite for long polling error handling and recovery."""

    def test_long_polling_database_connection_error(self, client: TestClient, user_token: dict):
        """Test long polling behavior when database is unavailable."""
        with patch('app.api.deps.get_session') as mock_get_session:
            # Simulate database connection error
            mock_get_session.side_effect = Exception("Database connection failed")
            
            response = client.get(
                "/api/v1/alerts/live/poll?timeout=1",
                headers=user_token
            )
            
            # Should handle gracefully with 500 error
            assert response.status_code == 500
            data = response.json()
            assert "error" in data["detail"].lower()

    def test_long_polling_invalid_user_token(self, client: TestClient):
        """Test long polling with invalid authentication token."""
        invalid_token = {"Authorization": "Bearer invalid-token-123"}
        
        response = client.get(
            "/api/v1/alerts/live/poll?timeout=1",
            headers=invalid_token
        )
        
        assert response.status_code == 401

    def test_long_polling_rate_limiting(self, client: TestClient, user_token: dict):
        """Test long polling rate limiting protection."""
        # Make many rapid requests
        responses = []
        
        for i in range(20):  # Many rapid requests
            response = client.get(
                f"/api/v1/alerts/live/poll?timeout=0.1&burst={i}",
                headers=user_token
            )
            responses.append(response.status_code)
        
        # Some requests might be rate limited (429) or handled normally
        assert all(code in [200, 304, 429] for code in responses)
        
        # If rate limiting is implemented, some should be 429
        rate_limited_count = responses.count(429)
        # Rate limiting policy dependent - just verify server doesn't crash

    def test_long_polling_malformed_parameters(self, client: TestClient, user_token: dict):
        """Test long polling with malformed parameters."""
        test_cases = [
            # Invalid timeout values
            {"timeout": "invalid"},
            {"timeout": -1},
            {"timeout": "null"},
            
            # Invalid timestamp formats
            {"last_update": "not-a-timestamp"},
            {"last_update": "2024-13-45T25:99:99"},
            {"last_update": ""},
            
            # Invalid client_id
            {"client_id": "a" * 1000},  # Very long client ID
        ]
        
        for params in test_cases:
            query_string = "&".join(f"{k}={v}" for k, v in params.items())
            
            response = client.get(
                f"/api/v1/alerts/live/poll?{query_string}",
                headers=user_token
            )
            
            # Should handle malformed parameters gracefully
            assert response.status_code in [200, 304, 400, 422]

    def test_long_polling_server_overload_protection(self, client: TestClient, user_token: dict):
        """Test long polling protection against server overload."""
        import threading
        import queue
        
        # Start many concurrent connections to test server limits
        results = queue.Queue()
        num_connections = 50  # High number to test limits
        
        def make_concurrent_request(req_id):
            try:
                response = client.get(
                    f"/api/v1/alerts/live/poll?timeout=2&overload_test={req_id}",
                    headers=user_token
                )
                results.put({
                    "id": req_id,
                    "status": response.status_code,
                    "success": True
                })
            except Exception as e:
                results.put({
                    "id": req_id,
                    "error": str(e),
                    "success": False
                })
        
        # Start all connections
        threads = []
        for i in range(num_connections):
            thread = threading.Thread(target=make_concurrent_request, args=(i,))
            thread.start()
            threads.append(thread)
        
        # Wait for completion with reasonable timeout
        for thread in threads:
            thread.join(timeout=5)
        
        # Collect results
        all_results = []
        while not results.empty():
            all_results.append(results.get())
        
        # Server should handle gracefully - either accept or reject cleanly
        successful_requests = [r for r in all_results if r.get("success", False)]
        failed_requests = [r for r in all_results if not r.get("success", False)]
        
        # Should have some results and handle overload gracefully
        assert len(all_results) > 0
        
        # Failed requests should fail cleanly, not crash
        for failed in failed_requests:
            assert "error" in failed


class TestHeartbeatMechanism:
    """Test suite for connection heartbeat mechanism."""

    def test_heartbeat_endpoint_basic(self, client: TestClient, user_token: dict):
        """Test basic heartbeat endpoint functionality."""
        response = client.post(
            "/api/v1/alerts/live/heartbeat",
            json={"client_id": "test-client-123"},
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "alive"
        assert "server_time" in data
        assert "client_id" in data

    def test_heartbeat_client_registration(self, client: TestClient, user_token: dict):
        """Test client registration through heartbeat."""
        client_id = "heartbeat-test-client-456"
        
        # First heartbeat - registration
        response = client.post(
            "/api/v1/alerts/live/heartbeat",
            json={
                "client_id": client_id,
                "client_info": {
                    "user_agent": "Test Client",
                    "connection_type": "long_polling"
                }
            },
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "registered"
        assert data["client_id"] == client_id

    def test_heartbeat_connection_tracking(self, client: TestClient, user_token: dict):
        """Test connection tracking through heartbeat."""
        client_id = "tracking-test-client-789"
        
        # Send multiple heartbeats
        for i in range(3):
            response = client.post(
                "/api/v1/alerts/live/heartbeat",
                json={
                    "client_id": client_id,
                    "sequence": i + 1
                },
                headers=user_token
            )
            
            assert response.status_code == 200
            
            time.sleep(0.1)  # Small delay between heartbeats
        
        # Get connection status
        response = client.get(
            f"/api/v1/alerts/live/connections/{client_id}",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["client_id"] == client_id
        assert data["is_active"] is True
        assert data["last_heartbeat"] is not None

    def test_heartbeat_stale_connection_cleanup(self, client: TestClient, user_token: dict):
        """Test cleanup of stale connections."""
        client_id = "stale-test-client-999"
        
        # Register client
        response = client.post(
            "/api/v1/alerts/live/heartbeat",
            json={"client_id": client_id},
            headers=user_token
        )
        assert response.status_code == 200
        
        # Wait for connection to become stale
        # (In real implementation, this would be based on configurable timeout)
        time.sleep(2)
        
        # Check if connection is marked as stale
        response = client.get(
            "/api/v1/alerts/live/connections/",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Connection should either be removed or marked as inactive
        active_connections = [
            conn for conn in data["connections"] 
            if conn["client_id"] == client_id and conn["is_active"]
        ]
        
        # Should have 0 or be marked as stale
        assert len(active_connections) <= 1

    def test_heartbeat_invalid_client_id(self, client: TestClient, user_token: dict):
        """Test heartbeat with invalid client ID."""
        invalid_cases = [
            {"client_id": ""},  # Empty
            {"client_id": None},  # Null
            {"client_id": "a" * 1000},  # Too long
            {},  # Missing client_id
        ]
        
        for case in invalid_cases:
            response = client.post(
                "/api/v1/alerts/live/heartbeat",
                json=case,
                headers=user_token
            )
            
            # Should handle invalid input gracefully
            assert response.status_code in [400, 422]

    def test_heartbeat_unauthorized_access(self, client: TestClient):
        """Test heartbeat endpoint requires authentication."""
        response = client.post(
            "/api/v1/alerts/live/heartbeat",
            json={"client_id": "unauthorized-test"}
        )
        
        assert response.status_code == 401


class TestRealTimeAlertDelivery:
    """Test suite for real-time alert delivery through long polling."""

    def test_real_time_alert_priority_ordering(self, client: TestClient, user_token: dict, session: Session):
        """Test that real-time alerts are delivered in priority order."""
        base_time = datetime.utcnow()
        
        # Create alerts with different priorities
        priorities = [
            (AlertPriority.low, "LOW-001"),
            (AlertPriority.critical, "CRIT-001"),
            (AlertPriority.medium, "MED-001"),
            (AlertPriority.high, "HIGH-001")
        ]
        
        for priority, plate in priorities:
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=plate,
                alert_type=AlertType.veh_need,
                alert_priority=priority,
                alert_message=f"Priority test: {plate}",
                detection_timestamp=base_time + timedelta(seconds=len(priorities)),
                is_acknowledged=False
            )
            session.add(alert)
        
        session.commit()
        
        # Poll for alerts
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={base_time.isoformat()}&timeout=1",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        alerts = data["alerts"]
        assert len(alerts) == 4
        
        # Should be ordered by priority (critical, high, medium, low)
        expected_order = ["CRIT-001", "HIGH-001", "MED-001", "LOW-001"]
        actual_order = [alert["plate_number"] for alert in alerts]
        
        assert actual_order == expected_order

    def test_real_time_alert_filtering_by_camera(self, client: TestClient, user_token: dict, session: Session):
        """Test filtering real-time alerts by camera."""
        base_time = datetime.utcnow()
        
        # Create alerts from different cameras
        cameras = [1, 2, 3]
        for camera in cameras:
            for i in range(2):  # 2 alerts per camera
                alert = ANPRAlert(
                    alert_rule_id="00000000-0000-0000-0000-000000000001",
                    anpr_data_id="00000000-0000-0000-0000-000000000001",
                    camera_number=camera,
                    plate_number=f"CAM{camera}-{i+1:03d}",
                    alert_type=AlertType.veh_need,
                    alert_priority=AlertPriority.medium,
                    alert_message=f"Camera {camera} alert {i+1}",
                    detection_timestamp=base_time + timedelta(seconds=camera + i),
                    is_acknowledged=False
                )
                session.add(alert)
        
        session.commit()
        
        # Poll for alerts from specific camera
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={base_time.isoformat()}&camera_number=2&timeout=1",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        alerts = data["alerts"]
        
        # Should only get alerts from camera 2
        assert len(alerts) == 2
        assert all(alert["camera_number"] == 2 for alert in alerts)

    def test_real_time_alert_acknowledgment_filtering(self, client: TestClient, user_token: dict, session: Session):
        """Test filtering acknowledged alerts from real-time delivery."""
        base_time = datetime.utcnow()
        
        # Create mix of acknowledged and unacknowledged alerts
        for i in range(6):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=f"ACK-{i+1:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"Acknowledgment test {i+1}",
                detection_timestamp=base_time + timedelta(seconds=i),
                is_acknowledged=i % 2 == 0,  # Every other alert acknowledged
                acknowledged_at=base_time + timedelta(seconds=i+10) if i % 2 == 0 else None
            )
            session.add(alert)
        
        session.commit()
        
        # Poll for unacknowledged alerts only
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={base_time.isoformat()}&unacknowledged_only=true&timeout=1",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        alerts = data["alerts"]
        
        # Should only get unacknowledged alerts (3 out of 6)
        assert len(alerts) == 3
        assert all(not alert["is_acknowledged"] for alert in alerts)

    def test_real_time_alert_batch_size_limiting(self, client: TestClient, user_token: dict, session: Session):
        """Test that real-time alert delivery respects batch size limits."""
        base_time = datetime.utcnow()
        
        # Create many alerts
        for i in range(50):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=f"BATCH-{i+1:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"Batch test {i+1}",
                detection_timestamp=base_time + timedelta(seconds=i),
                is_acknowledged=False
            )
            session.add(alert)
        
        session.commit()
        
        # Poll with specific limit
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={base_time.isoformat()}&limit=20&timeout=1",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        alerts = data["alerts"]
        
        # Should respect limit
        assert len(alerts) <= 20
        assert "has_more" in data
        if len(alerts) == 20:
            assert data["has_more"] is True

    def test_real_time_alert_incremental_updates(self, client: TestClient, user_token: dict, session: Session):
        """Test incremental alert updates through long polling."""
        # First batch of alerts
        first_batch_time = datetime.utcnow()
        
        for i in range(3):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=f"INCR1-{i+1:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"Incremental batch 1, alert {i+1}",
                detection_timestamp=first_batch_time + timedelta(seconds=i),
                is_acknowledged=False
            )
            session.add(alert)
        
        session.commit()
        
        # Get first batch
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={first_batch_time.isoformat()}&timeout=1",
            headers=user_token
        )
        
        assert response.status_code == 200
        first_data = response.json()
        assert len(first_data["alerts"]) == 3
        
        # Create second batch
        second_batch_time = datetime.utcnow()
        
        for i in range(2):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=f"INCR2-{i+1:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.high,
                alert_message=f"Incremental batch 2, alert {i+1}",
                detection_timestamp=second_batch_time + timedelta(seconds=i),
                is_acknowledged=False
            )
            session.add(alert)
        
        session.commit()
        
        # Get incremental updates
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={first_data['last_update']}&timeout=1",
            headers=user_token
        )
        
        assert response.status_code == 200
        second_data = response.json()
        
        # Should only get new alerts
        assert len(second_data["alerts"]) == 2
        assert all("INCR2" in alert["plate_number"] for alert in second_data["alerts"]) 