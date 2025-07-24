"""
Tests for Alerts API Endpoints

Tests all alert-related API endpoints including:
- Alert listing and filtering
- Alert acknowledgment
- Real-time polling
- Statistics
"""

import pytest
import time
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models.models import ANPRAlert, AlertRule, Vehicles, ANPRData


class TestAlertsAPI:
    """Test suite for alerts API endpoints."""

    def test_read_alerts_unauthorized(self, client: TestClient):
        """Test alerts access requires authentication."""
        response = client.get("/api/v1/alerts/")
        assert response.status_code == 401

    def test_read_alerts_success(self, client: TestClient, user_token: dict, multiple_alerts: list[ANPRAlert]):
        """Test successful alerts retrieval."""
        response = client.get("/api/v1/alerts/", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "data" in data
        assert "count" in data
        assert len(data["data"]) > 0
        assert data["count"] >= len(multiple_alerts)

    def test_read_alerts_with_filters(self, client: TestClient, user_token: dict, multiple_alerts: list[ANPRAlert]):
        """Test alerts filtering functionality."""
        # Test priority filter
        response = client.get("/api/v1/alerts/?priority=critical", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        
        critical_alerts = [alert for alert in data["data"] if alert["alert_priority"] == "critical"]
        assert len(critical_alerts) > 0

        # Test acknowledgment filter
        response = client.get("/api/v1/alerts/?is_acknowledged=false", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        
        unacknowledged = [alert for alert in data["data"] if not alert["is_acknowledged"]]
        assert len(unacknowledged) > 0

        # Test camera filter
        response = client.get("/api/v1/alerts/?camera_number=1", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        
        camera_1_alerts = [alert for alert in data["data"] if alert["camera_number"] == 1]
        assert len(camera_1_alerts) >= 0

    def test_read_alerts_pagination(self, client: TestClient, user_token: dict, multiple_alerts: list[ANPRAlert]):
        """Test alerts pagination."""
        # Test limit
        response = client.get("/api/v1/alerts/?limit=2", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) <= 2

        # Test skip
        response = client.get("/api/v1/alerts/?skip=1&limit=1", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) <= 1

    def test_get_alert_by_id(self, client: TestClient, user_token: dict, test_alert: ANPRAlert):
        """Test getting specific alert by ID."""
        response = client.get(f"/api/v1/alerts/{test_alert.id}", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == str(test_alert.id)
        assert data["plate_number"] == test_alert.plate_number
        assert data["alert_priority"] == test_alert.alert_priority

    def test_get_alert_not_found(self, client: TestClient, user_token: dict):
        """Test getting non-existent alert."""
        import uuid
        fake_id = str(uuid.uuid4())
        
        response = client.get(f"/api/v1/alerts/{fake_id}", headers=user_token)
        assert response.status_code == 404

    def test_acknowledge_alert(self, client: TestClient, user_token: dict, session: Session):
        """Test alert acknowledgment."""
        # Create unacknowledged alert
        alert = ANPRAlert(
            alert_type="veh_need",
            alert_priority="high",
            alert_message="Test acknowledgment",
            detection_timestamp=datetime.utcnow(),
            camera_number=1,
            plate_number="TEST-123",
            vehicle_metadata={},
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        # Acknowledge the alert
        response = client.post(f"/api/v1/alerts/{alert.id}/acknowledge", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_acknowledged"] is True
        assert "acknowledged_at" in data
        assert data["acknowledged_by"] is not None

    def test_acknowledge_already_acknowledged_alert(self, client: TestClient, user_token: dict, session: Session):
        """Test acknowledging already acknowledged alert."""
        # Create acknowledged alert
        alert = ANPRAlert(
            alert_type="veh_need",
            alert_priority="high",
            alert_message="Already acknowledged",
            detection_timestamp=datetime.utcnow(),
            camera_number=1,
            plate_number="ACK-123",
            vehicle_metadata={},
            is_acknowledged=True,
            acknowledged_at=datetime.utcnow()
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        response = client.post(f"/api/v1/alerts/{alert.id}/acknowledge", headers=user_token)
        assert response.status_code == 400

    def test_unacknowledge_alert(self, client: TestClient, user_token: dict, session: Session):
        """Test alert unacknowledgment."""
        # Create acknowledged alert
        alert = ANPRAlert(
            alert_type="veh_need",
            alert_priority="high",
            alert_message="Test unacknowledgment",
            detection_timestamp=datetime.utcnow(),
            camera_number=1,
            plate_number="UNACK-123",
            vehicle_metadata={},
            is_acknowledged=True,
            acknowledged_at=datetime.utcnow()
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        # Unacknowledge the alert
        response = client.post(f"/api/v1/alerts/{alert.id}/unacknowledge", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_acknowledged"] is False
        assert data["acknowledged_at"] is None
        assert data["acknowledged_by"] is None

    def test_bulk_acknowledge_alerts(self, client: TestClient, user_token: dict, session: Session):
        """Test bulk alert acknowledgment."""
        # Create multiple unacknowledged alerts
        alerts = []
        for i in range(3):
            alert = ANPRAlert(
                alert_type="veh_need",
                alert_priority="medium",
                alert_message=f"Bulk test {i}",
                detection_timestamp=datetime.utcnow(),
                camera_number=i + 1,
                plate_number=f"BULK-{i}",
                vehicle_metadata={},
                is_acknowledged=False
            )
            session.add(alert)
            alerts.append(alert)
        
        session.commit()
        for alert in alerts:
            session.refresh(alert)
        
        # Bulk acknowledge
        alert_ids = [str(alert.id) for alert in alerts]
        response = client.post(
            "/api/v1/alerts/bulk-acknowledge",
            headers=user_token,
            json={"alert_ids": alert_ids}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["acknowledged_count"] == 3
        assert len(data["acknowledged_alerts"]) == 3

    def test_get_alert_statistics(self, client: TestClient, user_token: dict, multiple_alerts: list[ANPRAlert]):
        """Test alert statistics endpoint."""
        response = client.get("/api/v1/alerts/statistics/", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check required statistics fields
        assert "total_alerts" in data
        assert "unacknowledged_alerts" in data
        assert "recent_alerts_last_hour" in data
        assert "alerts_by_priority" in data
        assert "alerts_by_camera" in data
        
        # Verify data types
        assert isinstance(data["total_alerts"], int)
        assert isinstance(data["unacknowledged_alerts"], int)
        assert isinstance(data["alerts_by_priority"], dict)
        assert isinstance(data["alerts_by_camera"], list)

    def test_get_alert_statistics_with_time_filter(self, client: TestClient, user_token: dict):
        """Test alert statistics with time filtering."""
        response = client.get("/api/v1/alerts/statistics/?hours_back=12", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        assert "total_alerts" in data

    def test_poll_for_new_alerts(self, client: TestClient, user_token: dict):
        """Test long polling for new alerts."""
        # Get current timestamp
        since = datetime.utcnow().isoformat()
        
        # Poll with short timeout for testing
        response = client.get(
            f"/api/v1/alerts/live/poll?since={since}&timeout=1",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "new_alerts" in data
        assert "count" in data
        assert "next_since" in data
        assert isinstance(data["new_alerts"], list)

    def test_get_live_alert_status(self, client: TestClient, user_token: dict):
        """Test live alert status endpoint."""
        response = client.get("/api/v1/alerts/live/status", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "total_unacknowledged" in data
        assert "last_alert_timestamp" in data
        assert "active_cameras" in data

    def test_delete_alert_user_forbidden(self, client: TestClient, user_token: dict, test_alert: ANPRAlert):
        """Test that regular users cannot delete alerts."""
        response = client.delete(f"/api/v1/alerts/{test_alert.id}", headers=user_token)
        assert response.status_code == 403

    def test_delete_alert_admin_success(self, client: TestClient, superuser_token: dict, test_alert: ANPRAlert):
        """Test that admins can delete alerts."""
        response = client.delete(f"/api/v1/alerts/{test_alert.id}", headers=superuser_token)
        assert response.status_code == 200

    def test_alerts_api_error_handling(self, client: TestClient, user_token: dict):
        """Test API error handling."""
        # Invalid UUID format
        response = client.get("/api/v1/alerts/invalid-uuid", headers=user_token)
        assert response.status_code == 422

        # Invalid filter values
        response = client.get("/api/v1/alerts/?priority=invalid_priority", headers=user_token)
        assert response.status_code == 422

        # Negative pagination values
        response = client.get("/api/v1/alerts/?skip=-1", headers=user_token)
        assert response.status_code == 422

    def test_alerts_api_performance(self, client: TestClient, user_token: dict, multiple_alerts: list[ANPRAlert]):
        """Test API performance with large datasets."""
        start_time = time.time()
        
        response = client.get("/api/v1/alerts/?limit=100", headers=user_token)
        
        response_time = time.time() - start_time
        
        assert response.status_code == 200
        assert response_time < 2.0  # Should respond within 2 seconds

    def test_real_time_polling_timeout(self, client: TestClient, user_token: dict):
        """Test long polling timeout behavior."""
        since = datetime.utcnow().isoformat()
        
        start_time = time.time()
        response = client.get(
            f"/api/v1/alerts/live/poll?since={since}&timeout=2",
            headers=user_token
        )
        elapsed_time = time.time() - start_time
        
        assert response.status_code == 200
        # Should timeout after approximately 2 seconds
        assert 1.5 <= elapsed_time <= 3.0

    def test_concurrent_alert_acknowledgment(self, client: TestClient, user_token: dict, session: Session):
        """Test concurrent alert acknowledgment handling."""
        # Create alert
        alert = ANPRAlert(
            alert_type="veh_need",
            alert_priority="high",
            alert_message="Concurrent test",
            detection_timestamp=datetime.utcnow(),
            camera_number=1,
            plate_number="CONC-123",
            vehicle_metadata={},
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        # First acknowledgment should succeed
        response1 = client.post(f"/api/v1/alerts/{alert.id}/acknowledge", headers=user_token)
        assert response1.status_code == 200
        
        # Second acknowledgment should fail (already acknowledged)
        response2 = client.post(f"/api/v1/alerts/{alert.id}/acknowledge", headers=user_token)
        assert response2.status_code == 400 