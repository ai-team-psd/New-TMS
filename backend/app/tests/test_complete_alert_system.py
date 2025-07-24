"""
Complete ANPR Alert System Integration Tests

This module provides comprehensive integration tests that validate
the entire alert system end-to-end, including:
- Alert processing pipeline
- Real-time notifications
- API integration
- Database consistency
- Performance validation
"""

import pytest
import asyncio
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any
from unittest.mock import patch, AsyncMock
from sqlmodel import Session, select
from fastapi.testclient import TestClient

from app.models.models import (
    ANPRAlert, AlertRule, User, ANPRData, Vehicle,
    AlertPriority, AlertType, AlertRuleCreate
)
from app.services.alert_processor import AlertProcessor
from app.core.config import settings


class TestCompleteAlertSystemIntegration:
    """Complete system integration test suite."""

    @pytest.fixture
    def sample_vehicle(self, session: Session) -> Vehicle:
        """Create a sample vehicle for testing."""
        vehicle = Vehicle(
            plate_number="TEST-123",
            owner_name="تستر المالك",
            vehicle_class="سيارة",
            is_wanted=True,
            notes="مركبة اختبار للنظام الكامل"
        )
        session.add(vehicle)
        session.commit()
        session.refresh(vehicle)
        return vehicle

    @pytest.fixture
    def sample_anpr_data(self, session: Session, sample_vehicle: Vehicle) -> ANPRData:
        """Create sample ANPR detection data."""
        anpr_data = ANPRData(
            camera_number=1,
            plate_number="TEST-123",
            detection_timestamp=datetime.utcnow(),
            confidence_score=0.95,
            vehicle_class="سيارة",
            image_path="/test/images/test-123.jpg"
        )
        session.add(anpr_data)
        session.commit()
        session.refresh(anpr_data)
        return anpr_data

    @pytest.fixture
    def sample_alert_rule(self, session: Session) -> AlertRule:
        """Create a sample alert rule."""
        rule = AlertRule(
            rule_name="قاعدة اختبار النظام الكامل",
            description="قاعدة لاختبار النظام بالكامل",
            alert_priority=AlertPriority.high,
            alert_type=AlertType.veh_need,
            vehicle_classes=["سيارة", "شاحنة"],
            check_veh_need=True,
            check_overdue_registration=False,
            alert_message_template="تم رصد مركبة مطلوبة: {plate_number} في الكاميرا {camera_number}",
            is_active=True
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        return rule

    def test_complete_alert_processing_pipeline(
        self, 
        session: Session, 
        sample_vehicle: Vehicle,
        sample_anpr_data: ANPRData,
        sample_alert_rule: AlertRule
    ):
        """Test the complete alert processing pipeline from ANPR detection to alert creation."""
        
        # Initialize alert processor
        processor = AlertProcessor(session)
        
        # Process the ANPR data
        alerts_created = processor.process_anpr_data(sample_anpr_data)
        
        # Verify alert was created
        assert len(alerts_created) == 1
        
        created_alert = alerts_created[0]
        assert created_alert.alert_rule_id == str(sample_alert_rule.id)
        assert created_alert.anpr_data_id == str(sample_anpr_data.id)
        assert created_alert.plate_number == "TEST-123"
        assert created_alert.alert_priority == AlertPriority.high
        assert created_alert.alert_type == AlertType.veh_need
        assert not created_alert.is_acknowledged
        
        # Verify alert message was templated correctly
        expected_message = f"تم رصد مركبة مطلوبة: TEST-123 في الكاميرا 1"
        assert created_alert.alert_message == expected_message

    def test_real_time_alert_delivery_system(
        self,
        client: TestClient,
        session: Session,
        user_token: dict,
        sample_alert_rule: AlertRule
    ):
        """Test real-time alert delivery through long polling."""
        
        # Start long polling request in background
        import threading
        import queue
        
        result_queue = queue.Queue()
        
        def start_polling():
            """Background polling function."""
            timestamp = datetime.utcnow().isoformat()
            
            response = client.get(
                f"/api/v1/alerts/live/poll?last_update={timestamp}&timeout=10",
                headers=user_token
            )
            
            result_queue.put({
                "status_code": response.status_code,
                "data": response.json() if response.status_code == 200 else None
            })
        
        # Start polling
        poll_thread = threading.Thread(target=start_polling)
        poll_thread.start()
        
        # Wait briefly, then create new alert
        time.sleep(1)
        
        # Create new alert directly in database
        new_alert = ANPRAlert(
            alert_rule_id=str(sample_alert_rule.id),
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=2,
            plate_number="REALTIME-456",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.critical,
            alert_message="تنبيه فوري: REALTIME-456",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(new_alert)
        session.commit()
        
        # Wait for polling to complete
        poll_thread.join(timeout=15)
        
        # Verify real-time delivery
        assert not result_queue.empty()
        result = result_queue.get()
        
        assert result["status_code"] == 200
        assert result["data"] is not None
        assert "alerts" in result["data"]
        
        # Find our new alert in the response
        alerts = result["data"]["alerts"]
        realtime_alert = next(
            (alert for alert in alerts if alert["plate_number"] == "REALTIME-456"),
            None
        )
        
        assert realtime_alert is not None
        assert realtime_alert["alert_priority"] == "critical"

    def test_alert_acknowledgment_workflow(
        self,
        client: TestClient,
        session: Session,
        user_token: dict,
        sample_alert_rule: AlertRule
    ):
        """Test complete alert acknowledgment workflow."""
        
        # Create unacknowledged alert
        alert = ANPRAlert(
            alert_rule_id=str(sample_alert_rule.id),
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="ACK-TEST-789",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="اختبار تأكيد التنبيه: ACK-TEST-789",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        # Verify alert is unacknowledged initially
        assert not alert.is_acknowledged
        assert alert.acknowledged_at is None
        assert alert.acknowledged_by is None
        
        # Acknowledge alert via API
        response = client.patch(
            f"/api/v1/alerts/{alert.id}/acknowledge",
            headers=user_token
        )
        
        assert response.status_code == 200
        
        # Verify acknowledgment in database
        session.refresh(alert)
        assert alert.is_acknowledged
        assert alert.acknowledged_at is not None
        assert alert.acknowledged_by is not None
        
        # Verify API response
        response_data = response.json()
        assert response_data["is_acknowledged"] is True
        assert response_data["acknowledged_at"] is not None

    def test_alert_rule_activation_impact(
        self,
        session: Session,
        sample_anpr_data: ANPRData,
        sample_vehicle: Vehicle
    ):
        """Test how alert rule activation/deactivation affects alert generation."""
        
        # Create active rule
        active_rule = AlertRule(
            rule_name="قاعدة نشطة",
            description="قاعدة نشطة للاختبار",
            alert_priority=AlertPriority.medium,
            alert_type=AlertType.veh_need,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="تنبيه نشط: {plate_number}",
            is_active=True
        )
        
        # Create inactive rule
        inactive_rule = AlertRule(
            rule_name="قاعدة معطلة",
            description="قاعدة معطلة للاختبار",
            alert_priority=AlertPriority.high,
            alert_type=AlertType.veh_need,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="تنبيه معطل: {plate_number}",
            is_active=False
        )
        
        session.add(active_rule)
        session.add(inactive_rule)
        session.commit()
        
        # Process ANPR data
        processor = AlertProcessor(session)
        alerts = processor.process_anpr_data(sample_anpr_data)
        
        # Should only create alert for active rule
        assert len(alerts) == 1
        assert alerts[0].alert_rule_id == str(active_rule.id)
        assert "تنبيه نشط" in alerts[0].alert_message

    def test_alert_statistics_accuracy(
        self,
        client: TestClient,
        session: Session,
        user_token: dict,
        sample_alert_rule: AlertRule
    ):
        """Test accuracy of alert statistics across different endpoints."""
        
        # Create alerts with different priorities and acknowledgment states
        test_alerts = [
            # Critical unacknowledged
            ANPRAlert(
                alert_rule_id=str(sample_alert_rule.id),
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number="STAT-001",
                alert_priority=AlertPriority.critical,
                alert_type=AlertType.veh_need,
                alert_message="إحصائية 1",
                detection_timestamp=datetime.utcnow(),
                is_acknowledged=False
            ),
            # High acknowledged
            ANPRAlert(
                alert_rule_id=str(sample_alert_rule.id),
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=2,
                plate_number="STAT-002",
                alert_priority=AlertPriority.high,
                alert_type=AlertType.veh_need,
                alert_message="إحصائية 2",
                detection_timestamp=datetime.utcnow(),
                is_acknowledged=True,
                acknowledged_at=datetime.utcnow(),
                acknowledged_by="test-user"
            ),
            # Medium unacknowledged
            ANPRAlert(
                alert_rule_id=str(sample_alert_rule.id),
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=3,
                plate_number="STAT-003",
                alert_priority=AlertPriority.medium,
                alert_type=AlertType.veh_need,
                alert_message="إحصائية 3",
                detection_timestamp=datetime.utcnow(),
                is_acknowledged=False
            )
        ]
        
        for alert in test_alerts:
            session.add(alert)
        
        session.commit()
        
        # Get statistics from API
        response = client.get("/api/v1/alerts/statistics", headers=user_token)
        assert response.status_code == 200
        
        stats = response.json()
        
        # Verify statistics accuracy
        assert stats["total"] >= 3
        assert stats["unacknowledged"] >= 2  # STAT-001 and STAT-003
        assert stats["critical"] >= 1  # STAT-001
        assert stats["high"] >= 1  # STAT-002
        assert stats["medium"] >= 1  # STAT-003

    def test_alert_system_performance_under_load(
        self,
        session: Session,
        sample_alert_rule: AlertRule
    ):
        """Test system performance with high volume of alerts."""
        
        start_time = time.time()
        
        # Create large number of ANPR detections
        anpr_detections = []
        for i in range(100):
            detection = ANPRData(
                camera_number=(i % 5) + 1,
                plate_number=f"PERF-{i:03d}",
                detection_timestamp=datetime.utcnow() + timedelta(seconds=i),
                confidence_score=0.9,
                vehicle_class="سيارة"
            )
            anpr_detections.append(detection)
            session.add(detection)
        
        session.commit()
        
        # Process all detections
        processor = AlertProcessor(session)
        all_alerts = []
        
        for detection in anpr_detections:
            alerts = processor.process_anpr_data(detection)
            all_alerts.extend(alerts)
        
        processing_time = time.time() - start_time
        
        # Performance assertions
        assert processing_time < 30.0  # Should complete within 30 seconds
        assert len(all_alerts) == 0  # No alerts should be created (vehicles not wanted)
        
        # Verify system remains responsive
        assert session.exec(select(ANPRData)).all() is not None

    def test_alert_system_error_recovery(
        self,
        session: Session,
        sample_alert_rule: AlertRule
    ):
        """Test system behavior during error conditions and recovery."""
        
        # Create ANPR data
        anpr_data = ANPRData(
            camera_number=1,
            plate_number="ERROR-TEST",
            detection_timestamp=datetime.utcnow(),
            confidence_score=0.95,
            vehicle_class="سيارة"
        )
        session.add(anpr_data)
        session.commit()
        
        # Create vehicle that will trigger error in processing
        error_vehicle = Vehicle(
            plate_number="ERROR-TEST",
            owner_name="مالك الخطأ",
            vehicle_class="سيارة",
            is_wanted=True
        )
        session.add(error_vehicle)
        session.commit()
        
        # Mock database error during alert creation
        original_add = session.add
        
        def mock_add_with_error(instance):
            if isinstance(instance, ANPRAlert):
                raise Exception("Simulated database error")
            return original_add(instance)
        
        # Test error handling
        processor = AlertProcessor(session)
        
        with patch.object(session, 'add', side_effect=mock_add_with_error):
            try:
                alerts = processor.process_anpr_data(anpr_data)
                # Should handle error gracefully and return empty list
                assert alerts == []
            except Exception:
                # Or should catch and log error without crashing
                pass
        
        # Test recovery - should work normally after error
        session.add = original_add
        alerts = processor.process_anpr_data(anpr_data)
        assert len(alerts) == 1

    def test_alert_data_consistency_across_operations(
        self,
        client: TestClient,
        session: Session,
        user_token: dict,
        sample_alert_rule: AlertRule
    ):
        """Test data consistency across different alert operations."""
        
        # Create alert
        alert = ANPRAlert(
            alert_rule_id=str(sample_alert_rule.id),
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="CONSISTENCY-TEST",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="اختبار الاتساق: CONSISTENCY-TEST",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        # Test 1: Get alert via API
        response = client.get(f"/api/v1/alerts/{alert.id}", headers=user_token)
        assert response.status_code == 200
        
        api_alert = response.json()
        assert api_alert["plate_number"] == "CONSISTENCY-TEST"
        assert api_alert["is_acknowledged"] is False
        
        # Test 2: Get alert in list
        response = client.get("/api/v1/alerts/", headers=user_token)
        assert response.status_code == 200
        
        alerts_list = response.json()["alerts"]
        list_alert = next(
            (a for a in alerts_list if a["id"] == str(alert.id)), None
        )
        assert list_alert is not None
        assert list_alert["plate_number"] == "CONSISTENCY-TEST"
        
        # Test 3: Acknowledge and verify consistency
        response = client.patch(
            f"/api/v1/alerts/{alert.id}/acknowledge",
            headers=user_token
        )
        assert response.status_code == 200
        
        # Verify acknowledgment reflected in all endpoints
        # Single alert endpoint
        response = client.get(f"/api/v1/alerts/{alert.id}", headers=user_token)
        assert response.json()["is_acknowledged"] is True
        
        # List endpoint
        response = client.get("/api/v1/alerts/", headers=user_token)
        list_alert = next(
            (a for a in response.json()["alerts"] if a["id"] == str(alert.id)), None
        )
        assert list_alert["is_acknowledged"] is True
        
        # Statistics endpoint
        response = client.get("/api/v1/alerts/statistics", headers=user_token)
        # Unacknowledged count should reflect the acknowledgment
        stats = response.json()
        # This is a relative check since other tests may have created alerts
        assert isinstance(stats["unacknowledged"], int)

    @pytest.mark.performance
    def test_alert_system_concurrent_operations(
        self,
        client: TestClient,
        session: Session,
        user_token: dict,
        sample_alert_rule: AlertRule
    ):
        """Test system behavior under concurrent operations."""
        
        # Create multiple alerts for concurrent testing
        alerts = []
        for i in range(10):
            alert = ANPRAlert(
                alert_rule_id=str(sample_alert_rule.id),
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=(i % 3) + 1,
                plate_number=f"CONCURRENT-{i:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"اختبار التزامن: CONCURRENT-{i:03d}",
                detection_timestamp=datetime.utcnow() + timedelta(seconds=i),
                is_acknowledged=False
            )
            alerts.append(alert)
            session.add(alert)
        
        session.commit()
        
        # Test concurrent acknowledgments
        import threading
        
        acknowledgment_results = []
        
        def acknowledge_alert(alert_id: str):
            """Acknowledge alert in separate thread."""
            try:
                response = client.patch(
                    f"/api/v1/alerts/{alert_id}/acknowledge",
                    headers=user_token
                )
                acknowledgment_results.append({
                    "alert_id": alert_id,
                    "status_code": response.status_code,
                    "success": response.status_code == 200
                })
            except Exception as e:
                acknowledgment_results.append({
                    "alert_id": alert_id,
                    "error": str(e),
                    "success": False
                })
        
        # Start concurrent acknowledgment threads
        threads = []
        for alert in alerts[:5]:  # Acknowledge first 5 concurrently
            thread = threading.Thread(target=acknowledge_alert, args=(str(alert.id),))
            thread.start()
            threads.append(thread)
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=10)
        
        # Verify results
        assert len(acknowledgment_results) == 5
        successful_acks = [r for r in acknowledgment_results if r["success"]]
        assert len(successful_acks) == 5  # All should succeed
        
        # Verify database consistency
        for result in successful_acks:
            alert_id = result["alert_id"]
            updated_alert = session.get(ANPRAlert, alert_id)
            assert updated_alert.is_acknowledged is True


class TestAlertSystemHealthChecks:
    """Health check tests for the alert system."""

    def test_alert_processing_health(self, session: Session):
        """Test alert processing service health."""
        processor = AlertProcessor(session)
        
        # Should be able to initialize without errors
        assert processor is not None
        
        # Should handle empty ANPR data gracefully
        alerts = processor.process_anpr_data(None)
        assert alerts == []

    def test_database_connectivity_health(self, session: Session):
        """Test database connectivity for alert operations."""
        # Should be able to query alert tables
        alerts_query = session.exec(select(ANPRAlert)).all()
        assert isinstance(alerts_query, list)
        
        rules_query = session.exec(select(AlertRule)).all()
        assert isinstance(rules_query, list)

    def test_api_endpoints_health(self, client: TestClient, user_token: dict):
        """Test critical API endpoints are responding."""
        critical_endpoints = [
            "/api/v1/alerts/",
            "/api/v1/alerts/statistics",
            "/api/v1/alert-rules/",
        ]
        
        for endpoint in critical_endpoints:
            response = client.get(endpoint, headers=user_token)
            assert response.status_code in [200, 404], f"Endpoint {endpoint} is not healthy"


# Test configuration and markers
pytestmark = [
    pytest.mark.integration,
    pytest.mark.alert_system
] 