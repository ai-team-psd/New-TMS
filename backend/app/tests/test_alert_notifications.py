"""
Tests for Alert Notifications

Tests for alert notification system including:
- Dashboard notification delivery
- Email notification sending  
- Real-time notification broadcasting
- Notification preferences and filtering
- Error handling and retry mechanisms
"""

import pytest
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock
from sqlmodel import Session

from app.models.models import (
    ANPRAlert, AlertRule, User, AlertPriority, AlertType,
    NotificationPreference, NotificationChannel
)


class TestDashboardNotifications:
    """Test suite for dashboard notification functionality."""

    def test_create_dashboard_notification_success(self, session: Session):
        """Test successful dashboard notification creation."""
        # Create test alert
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="DASH-123",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="Dashboard test: DASH-123",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        session.refresh(alert)
        
        # Test notification creation
        from app.services.notification_service import create_dashboard_notification
        
        notification_data = {
            "alert_id": str(alert.id),
            "title": "تنبيه جديد",
            "message": alert.alert_message,
            "priority": alert.alert_priority.value,
            "camera_number": alert.camera_number,
            "timestamp": alert.detection_timestamp.isoformat()
        }
        
        notification = create_dashboard_notification(notification_data)
        
        assert notification is not None
        assert notification["alert_id"] == str(alert.id)
        assert notification["title"] == "تنبيه جديد"
        assert notification["priority"] == "high"

    def test_dashboard_notification_priority_formatting(self, session: Session):
        """Test dashboard notification formatting for different priorities."""
        priorities = [
            (AlertPriority.low, "إشعار عادي"),
            (AlertPriority.medium, "تنبيه متوسط"),
            (AlertPriority.high, "تنبيه هام"),
            (AlertPriority.critical, "تنبيه عاجل")
        ]
        
        from app.services.notification_service import format_dashboard_notification
        
        for priority, expected_title in priorities:
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=f"PRI-{priority.value.upper()}",
                alert_type=AlertType.veh_need,
                alert_priority=priority,
                alert_message=f"Priority test: {priority.value}",
                detection_timestamp=datetime.utcnow(),
                is_acknowledged=False
            )
            
            notification = format_dashboard_notification(alert)
            
            assert notification["title"] == expected_title
            assert notification["priority"] == priority.value
            assert notification["icon"] == get_priority_icon(priority)

    def test_dashboard_notification_arabic_formatting(self, session: Session):
        """Test Arabic text formatting in dashboard notifications."""
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="عربي-١٢٣",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="تنبيه: مركبة عربي-١٢٣ في الكاميرا رقم ١",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        
        from app.services.notification_service import format_dashboard_notification
        
        notification = format_dashboard_notification(alert)
        
        assert "عربي-١٢٣" in notification["message"]
        assert notification["direction"] == "rtl"
        assert notification["language"] == "ar"

    def test_dashboard_notification_timestamp_formatting(self, session: Session):
        """Test timestamp formatting in dashboard notifications."""
        test_time = datetime(2024, 1, 15, 14, 30, 45)
        
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="TIME-123",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.medium,
            alert_message="Timestamp test: TIME-123",
            detection_timestamp=test_time,
            is_acknowledged=False
        )
        
        from app.services.notification_service import format_dashboard_notification
        
        notification = format_dashboard_notification(alert)
        
        assert notification["timestamp"] == test_time.isoformat()
        assert notification["display_time"] == "٢:٣٠ م"  # Arabic time format
        assert notification["relative_time"] == "منذ لحظات"

    def test_dashboard_notification_batch_processing(self, session: Session):
        """Test batch processing of dashboard notifications."""
        # Create multiple alerts
        alerts = []
        for i in range(10):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=(i % 3) + 1,
                plate_number=f"BATCH-{i:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"Batch test {i+1}: BATCH-{i:03d}",
                detection_timestamp=datetime.utcnow() - timedelta(minutes=i),
                is_acknowledged=False
            )
            alerts.append(alert)
            session.add(alert)
        
        session.commit()
        
        from app.services.notification_service import process_dashboard_notifications_batch
        
        notifications = process_dashboard_notifications_batch(alerts)
        
        assert len(notifications) == 10
        assert all("alert_id" in notif for notif in notifications)
        assert all("timestamp" in notif for notif in notifications)

    def test_dashboard_notification_deduplication(self, session: Session):
        """Test deduplication of similar dashboard notifications."""
        # Create similar alerts
        base_time = datetime.utcnow()
        
        for i in range(3):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number="DEDUP-123",  # Same plate
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.high,
                alert_message="Duplicate alert: DEDUP-123",
                detection_timestamp=base_time + timedelta(seconds=i),
                is_acknowledged=False
            )
            session.add(alert)
        
        session.commit()
        
        from app.services.notification_service import deduplicate_notifications
        
        # Should consolidate into single notification
        deduplicated = deduplicate_notifications(
            plate_number="DEDUP-123",
            time_window_minutes=5
        )
        
        assert deduplicated["count"] == 3
        assert deduplicated["latest_timestamp"] == (base_time + timedelta(seconds=2)).isoformat()
        assert "3 تنبيهات جديدة" in deduplicated["title"]


class TestEmailNotifications:
    """Test suite for email notification functionality."""

    @patch('app.services.email_service.send_email')
    def test_send_email_notification_success(self, mock_send_email, session: Session):
        """Test successful email notification sending."""
        mock_send_email.return_value = True
        
        # Create test alert
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="EMAIL-123",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.critical,
            alert_message="Email test: EMAIL-123",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        
        # Create test user
        user = User(
            email="test@example.com",
            full_name="Test User",
            hashed_password="hashed",
            is_active=True,
            notification_preferences={
                "email_alerts": True,
                "email_priority_threshold": "high"
            }
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import send_email_notification
        
        result = send_email_notification(alert, user)
        
        assert result is True
        mock_send_email.assert_called_once()
        
        # Verify email content
        call_args = mock_send_email.call_args
        assert call_args[1]["to"] == "test@example.com"
        assert "تنبيه عاجل" in call_args[1]["subject"]
        assert "EMAIL-123" in call_args[1]["body"]

    @patch('app.services.email_service.send_email')
    def test_email_notification_priority_threshold(self, mock_send_email, session: Session):
        """Test email notification priority threshold filtering."""
        # Create alerts with different priorities
        low_alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="LOW-123",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.low,
            alert_message="Low priority: LOW-123",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        
        critical_alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="CRIT-123",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.critical,
            alert_message="Critical priority: CRIT-123",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        
        session.add(low_alert)
        session.add(critical_alert)
        session.commit()
        
        # User only wants high+ priority emails
        user = User(
            email="threshold@example.com",
            full_name="Threshold User",
            hashed_password="hashed",
            is_active=True,
            notification_preferences={
                "email_alerts": True,
                "email_priority_threshold": "high"
            }
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import send_email_notification
        
        # Low priority should not send email
        low_result = send_email_notification(low_alert, user)
        assert low_result is False
        
        # Critical priority should send email
        critical_result = send_email_notification(critical_alert, user)
        assert critical_result is True
        
        # Only critical alert should trigger email
        assert mock_send_email.call_count == 1

    @patch('app.services.email_service.send_email')
    def test_email_notification_template_rendering(self, mock_send_email, session: Session):
        """Test email template rendering with Arabic content."""
        mock_send_email.return_value = True
        
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="تمبلت-١٢٣",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="اختبار القالب: مركبة تمبلت-١٢٣ في الكاميرا ١",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        
        user = User(
            email="template@example.com",
            full_name="مستخدم القالب",
            hashed_password="hashed",
            is_active=True,
            language_preference="ar",
            notification_preferences={"email_alerts": True}
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import send_email_notification
        
        send_email_notification(alert, user)
        
        call_args = mock_send_email.call_args
        email_body = call_args[1]["body"]
        
        # Verify Arabic content is properly rendered
        assert "تمبلت-١٢٣" in email_body
        assert "مستخدم القالب" in email_body
        assert "dir=\"rtl\"" in email_body  # RTL HTML directive
        assert "lang=\"ar\"" in email_body

    @patch('app.services.email_service.send_email')
    def test_email_notification_retry_mechanism(self, mock_send_email, session: Session):
        """Test email notification retry mechanism on failure."""
        # Simulate email service failure
        mock_send_email.side_effect = [False, False, True]  # Fail twice, then succeed
        
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="RETRY-123",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.critical,
            alert_message="Retry test: RETRY-123",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        
        user = User(
            email="retry@example.com",
            full_name="Retry User",
            hashed_password="hashed",
            is_active=True,
            notification_preferences={"email_alerts": True}
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import send_email_notification_with_retry
        
        result = send_email_notification_with_retry(alert, user, max_retries=3)
        
        assert result is True
        assert mock_send_email.call_count == 3  # 2 failures + 1 success

    @patch('app.services.email_service.send_email')
    def test_email_notification_batch_sending(self, mock_send_email, session: Session):
        """Test batch email notification sending."""
        mock_send_email.return_value = True
        
        # Create multiple alerts
        alerts = []
        for i in range(5):
            alert = ANPRAlert(
                alert_rule_id="00000000-0000-0000-0000-000000000001",
                anpr_data_id="00000000-0000-0000-0000-000000000001",
                camera_number=1,
                plate_number=f"BATCH-{i:03d}",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.high,
                alert_message=f"Batch email {i+1}: BATCH-{i:03d}",
                detection_timestamp=datetime.utcnow() - timedelta(minutes=i),
                is_acknowledged=False
            )
            alerts.append(alert)
            session.add(alert)
        
        session.commit()
        
        # Create users with email preferences
        users = []
        for i in range(3):
            user = User(
                email=f"batch{i+1}@example.com",
                full_name=f"Batch User {i+1}",
                hashed_password="hashed",
                is_active=True,
                notification_preferences={"email_alerts": True}
            )
            users.append(user)
            session.add(user)
        
        session.commit()
        
        from app.services.notification_service import send_batch_email_notifications
        
        results = send_batch_email_notifications(alerts, users)
        
        # Should send 5 alerts * 3 users = 15 emails
        assert len(results) == 15
        assert all(result["success"] for result in results)
        assert mock_send_email.call_count == 15

    def test_email_notification_disabled_users(self, session: Session):
        """Test that email notifications are not sent to users with disabled preferences."""
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="DISABLED-123",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.critical,
            alert_message="Disabled test: DISABLED-123",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        
        # User with email notifications disabled
        user = User(
            email="disabled@example.com",
            full_name="Disabled User",
            hashed_password="hashed",
            is_active=True,
            notification_preferences={
                "email_alerts": False,  # Disabled
                "email_priority_threshold": "low"
            }
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import send_email_notification
        
        result = send_email_notification(alert, user)
        
        assert result is False  # Should not send email


class TestRealTimeNotifications:
    """Test suite for real-time notification broadcasting."""

    @patch('app.services.websocket_service.broadcast_notification')
    def test_websocket_notification_broadcast(self, mock_broadcast):
        """Test real-time notification broadcasting via WebSocket."""
        mock_broadcast.return_value = True
        
        notification_data = {
            "type": "new_alert",
            "alert_id": "00000000-0000-0000-0000-000000000001",
            "priority": "critical",
            "message": "Real-time test alert",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        from app.services.notification_service import broadcast_realtime_notification
        
        result = broadcast_realtime_notification(notification_data)
        
        assert result is True
        mock_broadcast.assert_called_once_with(notification_data)

    @patch('app.services.websocket_service.send_to_user')
    def test_user_specific_notification_delivery(self, mock_send_to_user):
        """Test user-specific notification delivery."""
        mock_send_to_user.return_value = True
        
        user_id = "00000000-0000-0000-0000-000000000001"
        notification_data = {
            "type": "alert_acknowledged",
            "alert_id": "00000000-0000-0000-0000-000000000002",
            "message": "Your alert has been acknowledged",
            "user_id": user_id
        }
        
        from app.services.notification_service import send_user_notification
        
        result = send_user_notification(user_id, notification_data)
        
        assert result is True
        mock_send_to_user.assert_called_once_with(user_id, notification_data)

    @patch('app.services.websocket_service.get_connected_users')
    @patch('app.services.websocket_service.send_to_user')
    def test_notification_to_online_users_only(self, mock_send_to_user, mock_get_connected_users):
        """Test notifications are only sent to online users."""
        # Mock connected users
        connected_users = [
            "00000000-0000-0000-0000-000000000001",
            "00000000-0000-0000-0000-000000000002"
        ]
        mock_get_connected_users.return_value = connected_users
        mock_send_to_user.return_value = True
        
        notification_data = {
            "type": "system_alert",
            "message": "System maintenance in 10 minutes",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        from app.services.notification_service import broadcast_to_online_users
        
        result = broadcast_to_online_users(notification_data)
        
        assert result["sent_count"] == 2
        assert mock_send_to_user.call_count == 2

    def test_notification_channel_filtering(self, session: Session):
        """Test filtering notifications by user channel preferences."""
        # Create users with different notification preferences
        dashboard_user = User(
            email="dashboard@example.com",
            full_name="Dashboard User",
            hashed_password="hashed",
            is_active=True,
            notification_preferences={
                "dashboard_notifications": True,
                "email_alerts": False,
                "push_notifications": False
            }
        )
        
        all_channels_user = User(
            email="allchannels@example.com",
            full_name="All Channels User",
            hashed_password="hashed",
            is_active=True,
            notification_preferences={
                "dashboard_notifications": True,
                "email_alerts": True,
                "push_notifications": True
            }
        )
        
        session.add(dashboard_user)
        session.add(all_channels_user)
        session.commit()
        
        alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="FILTER-123",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="Channel filter test: FILTER-123",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        
        from app.services.notification_service import get_notification_channels_for_user
        
        dashboard_channels = get_notification_channels_for_user(dashboard_user, alert)
        all_channels = get_notification_channels_for_user(all_channels_user, alert)
        
        assert dashboard_channels == ["dashboard"]
        assert set(all_channels) == {"dashboard", "email", "push"}

    @patch('app.services.websocket_service.broadcast_notification')
    def test_notification_rate_limiting(self, mock_broadcast):
        """Test notification rate limiting to prevent spam."""
        mock_broadcast.return_value = True
        
        # Create many notifications in short time
        base_time = datetime.utcnow()
        notifications = []
        
        for i in range(20):  # Many notifications
            notification = {
                "type": "new_alert",
                "alert_id": f"00000000-0000-0000-0000-{i:012d}",
                "priority": "medium",
                "message": f"Rate limit test {i+1}",
                "timestamp": (base_time + timedelta(seconds=i)).isoformat()
            }
            notifications.append(notification)
        
        from app.services.notification_service import broadcast_with_rate_limiting
        
        results = broadcast_with_rate_limiting(
            notifications,
            max_per_minute=10,
            max_burst=5
        )
        
        # Should respect rate limits
        assert results["sent_count"] <= 10  # Max per minute
        assert results["throttled_count"] >= 10  # Some should be throttled
        assert results["queued_count"] >= 0  # Some might be queued


class TestNotificationPreferences:
    """Test suite for notification preferences management."""

    def test_user_notification_preferences_default(self, session: Session):
        """Test default notification preferences for new users."""
        user = User(
            email="newuser@example.com",
            full_name="New User",
            hashed_password="hashed",
            is_active=True
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import get_user_notification_preferences
        
        prefs = get_user_notification_preferences(user)
        
        # Default preferences should include dashboard notifications
        assert prefs["dashboard_notifications"] is True
        assert prefs["email_alerts"] is False  # Opt-in by default
        assert prefs["email_priority_threshold"] == "high"
        assert prefs["push_notifications"] is False

    def test_update_notification_preferences(self, session: Session):
        """Test updating user notification preferences."""
        user = User(
            email="updateprefs@example.com",
            full_name="Update Prefs User",
            hashed_password="hashed",
            is_active=True,
            notification_preferences={
                "dashboard_notifications": True,
                "email_alerts": False
            }
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import update_user_notification_preferences
        
        new_prefs = {
            "email_alerts": True,
            "email_priority_threshold": "medium",
            "push_notifications": True
        }
        
        updated_user = update_user_notification_preferences(user, new_prefs)
        
        assert updated_user.notification_preferences["email_alerts"] is True
        assert updated_user.notification_preferences["email_priority_threshold"] == "medium"
        assert updated_user.notification_preferences["push_notifications"] is True
        # Dashboard notifications should remain unchanged
        assert updated_user.notification_preferences["dashboard_notifications"] is True

    def test_notification_preferences_validation(self, session: Session):
        """Test validation of notification preferences."""
        user = User(
            email="validation@example.com",
            full_name="Validation User",
            hashed_password="hashed",
            is_active=True
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import validate_notification_preferences
        
        # Valid preferences
        valid_prefs = {
            "dashboard_notifications": True,
            "email_alerts": True,
            "email_priority_threshold": "high",
            "push_notifications": False
        }
        
        validation_result = validate_notification_preferences(valid_prefs)
        assert validation_result["is_valid"] is True
        
        # Invalid preferences
        invalid_prefs = {
            "dashboard_notifications": "yes",  # Should be boolean
            "email_priority_threshold": "super_high",  # Invalid value
            "unknown_preference": True  # Unknown key
        }
        
        validation_result = validate_notification_preferences(invalid_prefs)
        assert validation_result["is_valid"] is False
        assert len(validation_result["errors"]) >= 2

    def test_notification_preferences_inheritance(self, session: Session):
        """Test notification preferences inheritance from organization/role."""
        # Create users with different roles
        admin_user = User(
            email="admin@example.com",
            full_name="Admin User",
            hashed_password="hashed",
            is_active=True,
            is_superuser=True
        )
        
        operator_user = User(
            email="operator@example.com",
            full_name="Operator User",
            hashed_password="hashed",
            is_active=True,
            is_superuser=False
        )
        
        session.add(admin_user)
        session.add(operator_user)
        session.commit()
        
        from app.services.notification_service import get_role_based_preferences
        
        admin_prefs = get_role_based_preferences(admin_user)
        operator_prefs = get_role_based_preferences(operator_user)
        
        # Admins should get all notification types by default
        assert admin_prefs["email_alerts"] is True
        assert admin_prefs["email_priority_threshold"] == "low"  # All priorities
        
        # Operators should get limited notifications
        assert operator_prefs["email_priority_threshold"] == "high"  # High+ only

    def test_notification_quiet_hours(self, session: Session):
        """Test notification quiet hours functionality."""
        user = User(
            email="quiethours@example.com",
            full_name="Quiet Hours User",
            hashed_password="hashed",
            is_active=True,
            notification_preferences={
                "email_alerts": True,
                "quiet_hours_enabled": True,
                "quiet_hours_start": "22:00",
                "quiet_hours_end": "06:00",
                "emergency_override": True
            }
        )
        session.add(user)
        session.commit()
        
        from app.services.notification_service import should_send_notification
        
        # Test during quiet hours with low priority
        low_alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="QUIET-LOW",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.low,
            alert_message="Quiet hours low priority",
            detection_timestamp=datetime.now().replace(hour=23, minute=30),  # 11:30 PM
            is_acknowledged=False
        )
        
        # Test during quiet hours with critical priority
        critical_alert = ANPRAlert(
            alert_rule_id="00000000-0000-0000-0000-000000000001",
            anpr_data_id="00000000-0000-0000-0000-000000000001",
            camera_number=1,
            plate_number="QUIET-CRITICAL",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.critical,
            alert_message="Quiet hours critical priority",
            detection_timestamp=datetime.now().replace(hour=23, minute=30),  # 11:30 PM
            is_acknowledged=False
        )
        
        session.add(low_alert)
        session.add(critical_alert)
        session.commit()
        
        # Low priority should be suppressed during quiet hours
        should_send_low = should_send_notification(user, low_alert, "email")
        assert should_send_low is False
        
        # Critical priority should override quiet hours
        should_send_critical = should_send_notification(user, critical_alert, "email")
        assert should_send_critical is True


def get_priority_icon(priority: AlertPriority) -> str:
    """Helper function to get icon for priority level."""
    icons = {
        AlertPriority.low: "info",
        AlertPriority.medium: "warning",
        AlertPriority.high: "error",
        AlertPriority.critical: "emergency"
    }
    return icons.get(priority, "info") 