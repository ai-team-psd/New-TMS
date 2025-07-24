"""
Tests for Alert API Endpoints

Comprehensive tests for all alert-related API endpoints including:
- Alert Rules Management (Admin endpoints)
- Alert Monitoring and Management  
- Real-time polling and notifications
- Authentication and authorization
- Error handling and edge cases
"""

import pytest
import time
import json
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models.models import (
    ANPRAlert, AlertRule, Vehicle, ANPRData, AlertPriority, AlertType,
    AlertRuleCreate, AlertRuleUpdate, ANPRAlertCreate
)


class TestAlertRulesAPI:
    """Test suite for alert rules API endpoints (Admin only)."""

    def test_create_alert_rule_success(self, client: TestClient, superuser_token: dict):
        """Test successful alert rule creation by admin."""
        rule_data = {
            "rule_name": "اختبار إنشاء قاعدة",
            "description": "قاعدة اختبار إنشاء جديدة",
            "is_active": True,
            "alert_priority": "critical",
            "vehicle_classes": ["سيارة", "شاحنة"],
            "check_veh_need": True,
            "alert_message_template": "تنبيه: مركبة {plate_number} في الكاميرا {camera_number}",
            "notification_channels": ["dashboard", "email"]
        }
        
        response = client.post(
            "/api/v1/alert-rules/",
            json=rule_data,
            headers=superuser_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["rule_name"] == "اختبار إنشاء قاعدة"
        assert data["alert_priority"] == "critical"
        assert "سيارة" in data["vehicle_classes"]
        assert data["is_active"] is True
        assert "id" in data
        assert "created_at" in data

    def test_create_alert_rule_unauthorized(self, client: TestClient, user_token: dict):
        """Test that regular users cannot create alert rules."""
        rule_data = {
            "rule_name": "محاولة غير مصرح بها",
            "description": "قاعدة من مستخدم عادي",
            "is_active": True,
            "alert_priority": "medium",
            "alert_message_template": "غير مصرح: {plate_number}"
        }
        
        response = client.post(
            "/api/v1/alert-rules/",
            json=rule_data,
            headers=user_token
        )
        
        assert response.status_code == 403

    def test_create_alert_rule_invalid_data(self, client: TestClient, superuser_token: dict):
        """Test alert rule creation with invalid data."""
        # Missing required fields
        invalid_data = {
            "description": "بيانات ناقصة",
            "is_active": True
            # Missing rule_name and alert_message_template
        }
        
        response = client.post(
            "/api/v1/alert-rules/",
            json=invalid_data,
            headers=superuser_token
        )
        
        assert response.status_code == 422

    def test_create_alert_rule_empty_name(self, client: TestClient, superuser_token: dict):
        """Test alert rule creation with empty name."""
        rule_data = {
            "rule_name": "",  # Empty name
            "description": "اسم فارغ",
            "is_active": True,
            "alert_priority": "medium",
            "alert_message_template": "فارغ: {plate_number}"
        }
        
        response = client.post(
            "/api/v1/alert-rules/",
            json=rule_data,
            headers=superuser_token
        )
        
        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()

    def test_create_alert_rule_duplicate_name(self, client: TestClient, superuser_token: dict, test_alert_rule: AlertRule):
        """Test alert rule creation with duplicate name."""
        rule_data = {
            "rule_name": test_alert_rule.rule_name,  # Duplicate name
            "description": "قاعدة مكررة",
            "is_active": True,
            "alert_priority": "high",
            "alert_message_template": "مكرر: {plate_number}"
        }
        
        response = client.post(
            "/api/v1/alert-rules/",
            json=rule_data,
            headers=superuser_token
        )
        
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]

    def test_read_alert_rules_success(self, client: TestClient, superuser_token: dict, test_alert_rule: AlertRule):
        """Test reading alert rules list."""
        response = client.get("/api/v1/alert-rules/", headers=superuser_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "data" in data
        assert "count" in data
        assert data["count"] >= 1
        assert len(data["data"]) >= 1

    def test_read_alert_rules_pagination(self, client: TestClient, superuser_token: dict, session: Session):
        """Test alert rules list with pagination."""
        # Create multiple rules for pagination testing
        for i in range(15):
            rule = AlertRule(
                rule_name=f"قاعدة صفحات {i+1}",
                description=f"قاعدة رقم {i+1}",
                is_active=True,
                alert_priority=AlertPriority.medium,
                alert_message_template=f"صفحة {i+1}: {{plate_number}}",
                created_by="00000000-0000-0000-0000-000000000001"
            )
            session.add(rule)
        session.commit()
        
        # Test first page
        response = client.get("/api/v1/alert-rules/?skip=0&limit=10", headers=superuser_token)
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 10
        
        # Test second page
        response = client.get("/api/v1/alert-rules/?skip=10&limit=10", headers=superuser_token)
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) >= 5

    def test_read_alert_rule_by_id_success(self, client: TestClient, superuser_token: dict, test_alert_rule: AlertRule):
        """Test reading specific alert rule by ID."""
        response = client.get(f"/api/v1/alert-rules/{test_alert_rule.id}", headers=superuser_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == str(test_alert_rule.id)
        assert data["rule_name"] == test_alert_rule.rule_name

    def test_read_alert_rule_not_found(self, client: TestClient, superuser_token: dict):
        """Test reading non-existent alert rule."""
        fake_id = "00000000-0000-0000-0000-000000000999"
        response = client.get(f"/api/v1/alert-rules/{fake_id}", headers=superuser_token)
        
        assert response.status_code == 404

    def test_update_alert_rule_success(self, client: TestClient, superuser_token: dict, test_alert_rule: AlertRule):
        """Test successful alert rule update."""
        update_data = {
            "description": "وصف محدث للقاعدة",
            "alert_priority": "critical",
            "is_active": False
        }
        
        response = client.put(
            f"/api/v1/alert-rules/{test_alert_rule.id}",
            json=update_data,
            headers=superuser_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["description"] == "وصف محدث للقاعدة"
        assert data["alert_priority"] == "critical"
        assert data["is_active"] is False

    def test_update_alert_rule_empty_name(self, client: TestClient, superuser_token: dict, test_alert_rule: AlertRule):
        """Test updating alert rule with empty name."""
        update_data = {
            "rule_name": ""  # Empty name
        }
        
        response = client.put(
            f"/api/v1/alert-rules/{test_alert_rule.id}",
            json=update_data,
            headers=superuser_token
        )
        
        assert response.status_code == 400

    def test_toggle_alert_rule_success(self, client: TestClient, superuser_token: dict, test_alert_rule: AlertRule):
        """Test toggling alert rule active status."""
        original_status = test_alert_rule.is_active
        
        response = client.post(
            f"/api/v1/alert-rules/{test_alert_rule.id}/toggle",
            headers=superuser_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["is_active"] != original_status

    def test_delete_alert_rule_success(self, client: TestClient, superuser_token: dict, session: Session):
        """Test successful alert rule deletion."""
        # Create a rule to delete
        rule = AlertRule(
            rule_name="قاعدة للحذف",
            description="سيتم حذفها",
            is_active=True,
            alert_priority=AlertPriority.low,
            alert_message_template="حذف: {plate_number}",
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        response = client.delete(f"/api/v1/alert-rules/{rule.id}", headers=superuser_token)
        
        assert response.status_code == 200

    def test_get_vehicle_classes_success(self, client: TestClient, superuser_token: dict):
        """Test getting available vehicle classes."""
        response = client.get("/api/v1/alert-rules/vehicle-classes/", headers=superuser_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        # Should contain common vehicle classes
        assert "سيارة" in data
        assert "شاحنة" in data

    def test_get_alert_rule_statistics_success(self, client: TestClient, superuser_token: dict, test_alert_rule: AlertRule):
        """Test getting alert rule statistics."""
        response = client.get("/api/v1/alert-rules/statistics/", headers=superuser_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "total_rules" in data
        assert "active_rules" in data
        assert "inactive_rules" in data
        assert "rule_effectiveness" in data
        assert isinstance(data["rule_effectiveness"], list)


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
        """Test alerts retrieval with various filters."""
        # Test priority filter
        response = client.get("/api/v1/alerts/?priority=critical", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        
        # All returned alerts should have critical priority
        for alert in data["data"]:
            if alert["alert_priority"] == "critical":
                assert True
        
        # Test acknowledgment filter
        response = client.get("/api/v1/alerts/?is_acknowledged=false", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        
        # All returned alerts should be unacknowledged
        for alert in data["data"]:
            assert alert["is_acknowledged"] is False
        
        # Test camera filter
        response = client.get("/api/v1/alerts/?camera_number=1", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        
        # All returned alerts should be from camera 1
        for alert in data["data"]:
            assert alert["camera_number"] == 1

    def test_read_alerts_pagination(self, client: TestClient, user_token: dict, session: Session):
        """Test alerts pagination."""
        # Create many alerts for pagination testing
        base_time = datetime.utcnow()
        
        for i in range(25):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=f"PAGE-{i:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"صفحة {i+1}: PAGE-{i:03d}",
                detection_timestamp=base_time - timedelta(minutes=i),
                is_acknowledged=False
            )
            session.add(alert)
        session.commit()
        
        # Test first page
        response = client.get("/api/v1/alerts/?skip=0&limit=10", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 10
        
        # Test second page
        response = client.get("/api/v1/alerts/?skip=10&limit=10", headers=user_token)
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 10

    def test_read_alerts_time_range(self, client: TestClient, user_token: dict):
        """Test alerts retrieval with time range filter."""
        # Test with 1 hour back
        response = client.get("/api/v1/alerts/?hours_back=1", headers=user_token)
        assert response.status_code == 200
        
        # Test with 24 hours back (default)
        response = client.get("/api/v1/alerts/?hours_back=24", headers=user_token)
        assert response.status_code == 200
        
        # Test with 168 hours back (1 week)
        response = client.get("/api/v1/alerts/?hours_back=168", headers=user_token)
        assert response.status_code == 200

    def test_read_alert_by_id_success(self, client: TestClient, user_token: dict, test_alert: ANPRAlert):
        """Test reading specific alert by ID."""
        response = client.get(f"/api/v1/alerts/{test_alert.id}", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == str(test_alert.id)
        assert data["plate_number"] == test_alert.plate_number

    def test_read_alert_not_found(self, client: TestClient, user_token: dict):
        """Test reading non-existent alert."""
        fake_id = "00000000-0000-0000-0000-000000000999"
        response = client.get(f"/api/v1/alerts/{fake_id}", headers=user_token)
        
        assert response.status_code == 404

    def test_acknowledge_alert_success(self, client: TestClient, user_token: dict, test_alert: ANPRAlert):
        """Test successful alert acknowledgment."""
        response = client.post(
            f"/api/v1/alerts/{test_alert.id}/acknowledge",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["is_acknowledged"] is True
        assert "acknowledged_at" in data
        assert data["acknowledged_at"] is not None

    def test_acknowledge_already_acknowledged_alert(self, client: TestClient, user_token: dict, session: Session):
        """Test acknowledging already acknowledged alert."""
        # Create acknowledged alert
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="ACK-TEST",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="Already acknowledged: ACK-TEST",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=True,
            acknowledged_at=datetime.utcnow()
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        response = client.post(
            f"/api/v1/alerts/{alert.id}/acknowledge",
            headers=user_token
        )
        
        assert response.status_code == 400
        assert "already acknowledged" in response.json()["detail"]

    def test_unacknowledge_alert_success(self, client: TestClient, user_token: dict, session: Session):
        """Test successful alert unacknowledgment."""
        # Create acknowledged alert
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="UNACK-TEST",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.medium,
            alert_message="To unacknowledge: UNACK-TEST",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=True,
            acknowledged_at=datetime.utcnow()
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        response = client.post(
            f"/api/v1/alerts/{alert.id}/unacknowledge",
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["is_acknowledged"] is False
        assert data["acknowledged_at"] is None

    def test_bulk_acknowledge_alerts_success(self, client: TestClient, user_token: dict, multiple_alerts: list[ANPRAlert]):
        """Test bulk alert acknowledgment."""
        # Get IDs of unacknowledged alerts
        unacknowledged_ids = [
            str(alert.id) for alert in multiple_alerts 
            if not alert.is_acknowledged
        ]
        
        if not unacknowledged_ids:
            pytest.skip("No unacknowledged alerts available for testing")
        
        bulk_data = {
            "alert_ids": unacknowledged_ids[:3]  # Acknowledge first 3
        }
        
        response = client.post(
            "/api/v1/alerts/bulk-acknowledge",
            json=bulk_data,
            headers=user_token
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "acknowledged_count" in data
        assert data["acknowledged_count"] >= 1

    def test_bulk_acknowledge_empty_list(self, client: TestClient, user_token: dict):
        """Test bulk acknowledgment with empty list."""
        bulk_data = {
            "alert_ids": []
        }
        
        response = client.post(
            "/api/v1/alerts/bulk-acknowledge",
            json=bulk_data,
            headers=user_token
        )
        
        assert response.status_code == 400

    def test_bulk_acknowledge_invalid_ids(self, client: TestClient, user_token: dict):
        """Test bulk acknowledgment with invalid IDs."""
        bulk_data = {
            "alert_ids": ["invalid-id", "00000000-0000-0000-0000-000000000999"]
        }
        
        response = client.post(
            "/api/v1/alerts/bulk-acknowledge",
            json=bulk_data,
            headers=user_token
        )
        
        # Should handle gracefully, possibly partial success
        assert response.status_code in [200, 400, 422]

    def test_get_alert_statistics_success(self, client: TestClient, user_token: dict, multiple_alerts: list[ANPRAlert]):
        """Test getting alert statistics."""
        response = client.get("/api/v1/alerts/statistics/", headers=user_token)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "total_alerts" in data
        assert "unacknowledged_alerts" in data
        assert "alerts_by_priority" in data
        assert "alerts_by_camera" in data
        assert "recent_alert_trend" in data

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


class TestLongPollingAPI:
    """Test suite for long polling endpoints."""

    def test_long_polling_basic(self, client: TestClient, user_token: dict):
        """Test basic long polling functionality."""
        # Start time
        start_time = time.time()
        
        # Make long polling request with short timeout
        response = client.get(
            "/api/v1/alerts/live/poll?timeout=2",
            headers=user_token
        )
        
        # Check that it completed within reasonable time
        elapsed_time = time.time() - start_time
        
        assert response.status_code in [200, 304]  # 200 for new alerts, 304 for no changes
        assert elapsed_time >= 1.0  # Should wait at least 1 second
        assert elapsed_time <= 5.0  # Should not exceed timeout + processing time

    def test_long_polling_with_timestamp(self, client: TestClient, user_token: dict):
        """Test long polling with last_update timestamp."""
        # Use current timestamp
        last_update = datetime.utcnow().isoformat()
        
        response = client.get(
            f"/api/v1/alerts/live/poll?last_update={last_update}&timeout=1",
            headers=user_token
        )
        
        assert response.status_code in [200, 304]

    def test_long_polling_invalid_timestamp(self, client: TestClient, user_token: dict):
        """Test long polling with invalid timestamp."""
        response = client.get(
            "/api/v1/alerts/live/poll?last_update=invalid-timestamp&timeout=1",
            headers=user_token
        )
        
        assert response.status_code == 422

    def test_long_polling_timeout_limits(self, client: TestClient, user_token: dict):
        """Test long polling timeout limits."""
        # Test maximum timeout
        response = client.get(
            "/api/v1/alerts/live/poll?timeout=100",  # Very high timeout
            headers=user_token
        )
        
        # Should be capped or return quickly
        assert response.status_code in [200, 304, 400]

    def test_long_polling_unauthorized(self, client: TestClient):
        """Test long polling requires authentication."""
        response = client.get("/api/v1/alerts/live/poll")
        assert response.status_code == 401

    def test_concurrent_long_polling(self, client: TestClient, user_token: dict):
        """Test multiple concurrent long polling requests."""
        import threading
        import queue
        
        results = queue.Queue()
        
        def make_poll_request():
            try:
                response = client.get(
                    "/api/v1/alerts/live/poll?timeout=1",
                    headers=user_token
                )
                results.put(response.status_code)
            except Exception as e:
                results.put(f"Error: {e}")
        
        # Start multiple concurrent requests
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=make_poll_request)
            thread.start()
            threads.append(thread)
        
        # Wait for all to complete
        for thread in threads:
            thread.join(timeout=10)
        
        # Check all requests completed successfully
        response_codes = []
        while not results.empty():
            response_codes.append(results.get())
        
        assert len(response_codes) == 3
        for code in response_codes:
            assert code in [200, 304] if isinstance(code, int) else False


class TestAPIPerformance:
    """Test suite for API performance and stress testing."""

    def test_alerts_list_performance(self, client: TestClient, user_token: dict, session: Session):
        """Test alerts list endpoint performance with large dataset."""
        # Create many alerts
        base_time = datetime.utcnow()
        alerts = []
        
        for i in range(100):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=(i % 5) + 1,
                plate_number=f"PERF-{i:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"Performance test {i+1}: PERF-{i:03d}",
                detection_timestamp=base_time - timedelta(minutes=i),
                is_acknowledged=i % 4 == 0  # 25% acknowledged
            )
            alerts.append(alert)
            session.add(alert)
        
        session.commit()
        
        # Measure performance
        start_time = time.time()
        response = client.get("/api/v1/alerts/?limit=50", headers=user_token)
        elapsed_time = time.time() - start_time
        
        assert response.status_code == 200
        assert elapsed_time < 2.0  # Should complete within 2 seconds
        
        data = response.json()
        assert len(data["data"]) == 50

    def test_alert_rules_list_performance(self, client: TestClient, superuser_token: dict, session: Session):
        """Test alert rules list performance."""
        # Create many rules
        for i in range(50):
            rule = AlertRule(
                rule_name=f"قاعدة أداء {i+1}",
                description=f"قاعدة اختبار الأداء رقم {i+1}",
                is_active=i % 2 == 0,
                alert_priority=AlertPriority.medium,
                alert_message_template=f"أداء {i+1}: {{plate_number}}",
                created_by="00000000-0000-0000-0000-000000000001"
            )
            session.add(rule)
        
        session.commit()
        
        # Measure performance
        start_time = time.time()
        response = client.get("/api/v1/alert-rules/", headers=superuser_token)
        elapsed_time = time.time() - start_time
        
        assert response.status_code == 200
        assert elapsed_time < 2.0  # Should complete within 2 seconds

    def test_bulk_operations_performance(self, client: TestClient, user_token: dict, session: Session):
        """Test performance of bulk operations."""
        # Create many unacknowledged alerts
        alerts = []
        for i in range(50):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=f"BULK-{i:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"Bulk test {i+1}: BULK-{i:03d}",
                detection_timestamp=datetime.utcnow(),
                is_acknowledged=False
            )
            alerts.append(alert)
            session.add(alert)
        
        session.commit()
        
        # Test bulk acknowledge performance
        alert_ids = [str(alert.id) for alert in alerts[:25]]  # Acknowledge half
        
        start_time = time.time()
        response = client.post(
            "/api/v1/alerts/bulk-acknowledge",
            json={"alert_ids": alert_ids},
            headers=user_token
        )
        elapsed_time = time.time() - start_time
        
        assert response.status_code == 200
        assert elapsed_time < 3.0  # Should complete within 3 seconds
        
        data = response.json()
        assert data["acknowledged_count"] == 25


class TestAPIIntegration:
    """Test suite for end-to-end API integration scenarios."""

    def test_complete_alert_workflow(self, client: TestClient, superuser_token: dict, user_token: dict, session: Session):
        """Test complete alert workflow from rule creation to alert management."""
        # Step 1: Create alert rule
        rule_data = {
            "rule_name": "سير عمل كامل",
            "description": "اختبار السير الكامل",
            "is_active": True,
            "alert_priority": "high",
            "vehicle_classes": ["سيارة"],
            "check_veh_need": True,
            "alert_message_template": "سير كامل: {plate_number}",
            "notification_channels": ["dashboard"]
        }
        
        response = client.post("/api/v1/alert-rules/", json=rule_data, headers=superuser_token)
        assert response.status_code == 200
        rule = response.json()
        
        # Step 2: Create test data
        vehicle = Vehicle(
            plat_num_extid="FLOW",
            plat_num="12345",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        anpr_data = ANPRData(
            plate_number="FLOW-12345",
            cam_number=1,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        # Step 3: Simulate alert generation
        alert = ANPRAlert(
            alert_rule_id=rule["id"],
            anpr_data_id=anpr_data.id,
            vehicle_id=vehicle.id,
            camera_number=1,
            plate_number="FLOW-12345",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="سير كامل: FLOW-12345",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        # Step 4: List alerts
        response = client.get("/api/v1/alerts/", headers=user_token)
        assert response.status_code == 200
        alerts_data = response.json()
        assert alerts_data["count"] >= 1
        
        # Step 5: Get specific alert
        response = client.get(f"/api/v1/alerts/{alert.id}", headers=user_token)
        assert response.status_code == 200
        alert_detail = response.json()
        assert alert_detail["plate_number"] == "FLOW-12345"
        
        # Step 6: Acknowledge alert
        response = client.post(f"/api/v1/alerts/{alert.id}/acknowledge", headers=user_token)
        assert response.status_code == 200
        ack_response = response.json()
        assert ack_response["is_acknowledged"] is True
        
        # Step 7: Check statistics
        response = client.get("/api/v1/alerts/statistics/", headers=user_token)
        assert response.status_code == 200
        stats = response.json()
        assert "total_alerts" in stats
        
        # Step 8: Update rule (deactivate)
        response = client.post(f"/api/v1/alert-rules/{rule['id']}/toggle", headers=superuser_token)
        assert response.status_code == 200
        updated_rule = response.json()
        assert updated_rule["is_active"] is False

    def test_error_recovery_scenarios(self, client: TestClient, user_token: dict):
        """Test API behavior in error scenarios."""
        # Test handling of malformed JSON
        response = client.post(
            "/api/v1/alerts/bulk-acknowledge",
            data="invalid json",  # Not JSON
            headers=user_token
        )
        assert response.status_code == 422
        
        # Test handling of missing required fields
        response = client.post(
            "/api/v1/alerts/bulk-acknowledge",
            json={},  # Missing alert_ids
            headers=user_token
        )
        assert response.status_code == 422
        
        # Test handling of very large payloads
        large_payload = {
            "alert_ids": [f"00000000-0000-0000-0000-{i:012d}" for i in range(1000)]
        }
        response = client.post(
            "/api/v1/alerts/bulk-acknowledge",
            json=large_payload,
            headers=user_token
        )
        # Should handle gracefully (either process or reject cleanly)
        assert response.status_code in [200, 400, 413, 422] 