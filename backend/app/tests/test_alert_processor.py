"""
Tests for Alert Processing Logic

Critical tests for ANPR Alert System processing engine including:
- Plate number matching with concatenated format (CRITICAL)
- Alert rule evaluation
- Alert generation workflow  
- Edge cases and error handling
"""

import pytest
from datetime import datetime, timedelta
from sqlmodel import Session

from app.models.models import (
    AlertRule, ANPRAlert, ANPRData, Vehicle, AlertRuleCreate, 
    AlertPriority, AlertType
)
from app.services.alert_processor import AlertProcessor


class TestAlertProcessor:
    """Test suite for alert processing engine."""

    def test_match_vehicle_by_plate_success(self, session: Session):
        """Test successful vehicle matching with concatenated plate format."""
        # Create test vehicle with separate plate fields
        vehicle = Vehicle(
            plat_num_extid="39",
            plat_num="22814",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        session.commit()
        session.refresh(vehicle)
        
        processor = AlertProcessor(session)
        
        # Test matching with concatenated plate number
        found_vehicle = processor.match_vehicle_by_plate("39-22814")
        
        assert found_vehicle is not None
        assert found_vehicle.id == vehicle.id
        assert found_vehicle.plat_num_extid == "39"
        assert found_vehicle.plat_num == "22814"

    def test_match_vehicle_by_plate_case_insensitive(self, session: Session):
        """Test case-insensitive plate matching."""
        vehicle = Vehicle(
            plat_num_extid="AB",
            plat_num="12345",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        session.commit()
        
        processor = AlertProcessor(session)
        
        # Test various case combinations
        test_cases = ["AB-12345", "ab-12345", "Ab-12345", "aB-12345"]
        
        for plate_test in test_cases:
            found_vehicle = processor.match_vehicle_by_plate(plate_test)
            assert found_vehicle is not None
            assert found_vehicle.id == vehicle.id

    def test_match_vehicle_by_plate_edge_cases(self, session: Session):
        """Test plate matching edge cases: NULL values, empty strings."""
        # Test with NULL values
        vehicle_null = Vehicle(
            plat_num_extid=None,
            plat_num="12345",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle_null)
        
        # Test with empty strings
        vehicle_empty = Vehicle(
            plat_num_extid="",
            plat_num="67890",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle_empty)
        
        session.commit()
        
        processor = AlertProcessor(session)
        
        # These should not match
        assert processor.match_vehicle_by_plate("12345") is None
        assert processor.match_vehicle_by_plate("-12345") is None
        assert processor.match_vehicle_by_plate("-67890") is None

    def test_match_vehicle_by_plate_no_match(self, session: Session):
        """Test plate matching when no vehicle exists."""
        processor = AlertProcessor(session)
        
        # Non-existent plate numbers
        assert processor.match_vehicle_by_plate("99-99999") is None
        assert processor.match_vehicle_by_plate("XX-YYYYY") is None
        assert processor.match_vehicle_by_plate("") is None
        assert processor.match_vehicle_by_plate(None) is None

    def test_match_vehicle_by_plate_special_characters(self, session: Session):
        """Test plate matching with special characters and formats."""
        vehicle = Vehicle(
            plat_num_extid="ص",  # Arabic letter
            plat_num="123",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        session.commit()
        
        processor = AlertProcessor(session)
        
        found_vehicle = processor.match_vehicle_by_plate("ص-123")
        assert found_vehicle is not None
        assert found_vehicle.id == vehicle.id

    def test_evaluate_alert_rules_veh_need_match(self, session: Session):
        """Test alert rule evaluation for veh_need criteria."""
        # Create vehicle with veh_need=True
        vehicle = Vehicle(
            plat_num_extid="39",
            plat_num="22814",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        # Create alert rule checking veh_need
        rule = AlertRule(
            rule_name="مركبات مطلوبة",
            description="تنبيه للمركبات المطلوبة",
            is_active=True,
            alert_priority=AlertPriority.critical,
            vehicle_classes=[],
            check_veh_need=True,
            alert_message_template="مركبة مطلوبة رصدت: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        # Create ANPR data
        anpr_data = ANPRData(
            plate_number="39-22814",
            cam_number=1,
            detection_timestamp=datetime.utcnow(),
            confidence=0.95
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        matching_rules = processor.evaluate_alert_rules(vehicle, anpr_data)
        
        assert len(matching_rules) == 1
        assert matching_rules[0].id == rule.id

    def test_evaluate_alert_rules_vehicle_class_match(self, session: Session):
        """Test alert rule evaluation for vehicle class criteria."""
        vehicle = Vehicle(
            plat_num_extid="40",
            plat_num="12345",
            veh_need=False,
            veh_class="شاحنة"
        )
        session.add(vehicle)
        
        # Create rule for trucks
        rule = AlertRule(
            rule_name="مراقبة الشاحنات",
            description="تنبيه لجميع الشاحنات",
            is_active=True,
            alert_priority=AlertPriority.medium,
            vehicle_classes=["شاحنة"],
            check_veh_need=False,
            alert_message_template="شاحنة مرصودة: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        anpr_data = ANPRData(
            plate_number="40-12345",
            cam_number=2,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        matching_rules = processor.evaluate_alert_rules(vehicle, anpr_data)
        
        assert len(matching_rules) == 1
        assert matching_rules[0].alert_priority == AlertPriority.medium

    def test_evaluate_alert_rules_no_match(self, session: Session):
        """Test alert rule evaluation when no rules match."""
        vehicle = Vehicle(
            plat_num_extid="41",
            plat_num="99999",
            veh_need=False,
            veh_class="دراجة نارية"
        )
        session.add(vehicle)
        
        # Create rule that doesn't match
        rule = AlertRule(
            rule_name="سيارات فقط",
            description="تنبيه للسيارات فقط",
            is_active=True,
            alert_priority=AlertPriority.low,
            vehicle_classes=["سيارة"],
            check_veh_need=False,
            alert_message_template="سيارة: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        anpr_data = ANPRData(
            plate_number="41-99999",
            cam_number=1,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        matching_rules = processor.evaluate_alert_rules(vehicle, anpr_data)
        
        assert len(matching_rules) == 0

    def test_evaluate_alert_rules_inactive_rule(self, session: Session):
        """Test that inactive alert rules are not evaluated."""
        vehicle = Vehicle(
            plat_num_extid="42",
            plat_num="54321",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        # Create inactive rule
        rule = AlertRule(
            rule_name="قاعدة معطلة",
            description="قاعدة غير نشطة",
            is_active=False,  # Inactive
            alert_priority=AlertPriority.high,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="تنبيه: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        anpr_data = ANPRData(
            plate_number="42-54321",
            cam_number=1,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        matching_rules = processor.evaluate_alert_rules(vehicle, anpr_data)
        
        assert len(matching_rules) == 0

    def test_generate_alert_from_rule(self, session: Session):
        """Test alert generation from matching rule and vehicle."""
        vehicle = Vehicle(
            plat_num_extid="39",
            plat_num="22814",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        rule = AlertRule(
            rule_name="اختبار إنتاج التنبيه",
            description="اختبار",
            is_active=True,
            alert_priority=AlertPriority.critical,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="مركبة مطلوبة: {plate_number} في الكاميرا {camera_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        anpr_data = ANPRData(
            plate_number="39-22814",
            cam_number=3,
            detection_timestamp=datetime.utcnow(),
            confidence=0.92,
            vehicle_metadata={"color": "blue", "type": "sedan"}
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        alert = processor.generate_alert(rule, vehicle, anpr_data)
        
        assert alert is not None
        assert alert.plate_number == "39-22814"
        assert alert.camera_number == 3
        assert alert.alert_priority == AlertPriority.critical
        assert alert.vehicle_id == vehicle.id
        assert alert.alert_rule_id == rule.id
        assert not alert.is_acknowledged
        assert "39-22814" in alert.alert_message
        assert "3" in alert.alert_message

    def test_process_anpr_detection_full_workflow(self, session: Session):
        """Test complete ANPR detection processing workflow."""
        # Setup: Create vehicle, rule, and ANPR detection
        vehicle = Vehicle(
            plat_num_extid="45",
            plat_num="67890",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        rule = AlertRule(
            rule_name="سير العمل الكامل",
            description="اختبار السير الكامل",
            is_active=True,
            alert_priority=AlertPriority.high,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="مركبة مرصودة: {plate_number}",
            notification_channels=["dashboard", "email"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        anpr_data = ANPRData(
            plate_number="45-67890",
            cam_number=5,
            detection_timestamp=datetime.utcnow(),
            confidence=0.88,
            vehicle_metadata={"speed": 60, "direction": "north"}
        )
        session.add(anpr_data)
        session.commit()
        
        # Execute: Process the detection
        processor = AlertProcessor(session)
        generated_alerts = processor.process_anpr_detection(anpr_data)
        
        # Verify: Check results
        assert len(generated_alerts) == 1
        alert = generated_alerts[0]
        
        assert alert.plate_number == "45-67890"
        assert alert.camera_number == 5
        assert alert.alert_priority == AlertPriority.high
        assert alert.vehicle_id == vehicle.id
        assert alert.alert_rule_id == rule.id
        
        # Verify alert was saved to database
        saved_alert = session.get(ANPRAlert, alert.id)
        assert saved_alert is not None
        assert saved_alert.vehicle_metadata is not None

    def test_process_anpr_detection_no_vehicle_match(self, session: Session):
        """Test ANPR processing when no vehicle matches the plate."""
        anpr_data = ANPRData(
            plate_number="99-99999",  # No matching vehicle
            cam_number=1,
            detection_timestamp=datetime.utcnow(),
            confidence=0.95
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        generated_alerts = processor.process_anpr_detection(anpr_data)
        
        assert len(generated_alerts) == 0

    def test_process_anpr_detection_vehicle_no_rules(self, session: Session):
        """Test ANPR processing when vehicle exists but no rules match."""
        # Create vehicle that doesn't match any rules
        vehicle = Vehicle(
            plat_num_extid="50",
            plat_num="55555",
            veh_need=False,  # Not wanted
            veh_class="دراجة نارية"  # Motorcycle
        )
        session.add(vehicle)
        
        # Create rule for cars only
        rule = AlertRule(
            rule_name="سيارات فقط",
            description="للسيارات فقط",
            is_active=True,
            alert_priority=AlertPriority.medium,
            vehicle_classes=["سيارة"],
            check_veh_need=False,
            alert_message_template="سيارة: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        anpr_data = ANPRData(
            plate_number="50-55555",
            cam_number=1,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        generated_alerts = processor.process_anpr_detection(anpr_data)
        
        assert len(generated_alerts) == 0

    def test_multiple_rules_match_same_vehicle(self, session: Session):
        """Test when multiple alert rules match the same vehicle detection."""
        vehicle = Vehicle(
            plat_num_extid="60",
            plat_num="12345",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        # Create multiple matching rules
        rule1 = AlertRule(
            rule_name="مركبات مطلوبة",
            description="للمركبات المطلوبة",
            is_active=True,
            alert_priority=AlertPriority.critical,
            vehicle_classes=[],
            check_veh_need=True,
            alert_message_template="مطلوبة: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        
        rule2 = AlertRule(
            rule_name="مراقبة السيارات",
            description="لجميع السيارات",
            is_active=True,
            alert_priority=AlertPriority.low,
            vehicle_classes=["سيارة"],
            check_veh_need=False,
            alert_message_template="سيارة: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        
        session.add(rule1)
        session.add(rule2)
        session.commit()
        
        anpr_data = ANPRData(
            plate_number="60-12345",
            cam_number=2,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        generated_alerts = processor.process_anpr_detection(anpr_data)
        
        # Should generate alerts for both rules
        assert len(generated_alerts) == 2
        
        priorities = [alert.alert_priority for alert in generated_alerts]
        assert AlertPriority.critical in priorities
        assert AlertPriority.low in priorities

    def test_alert_message_template_formatting(self, session: Session):
        """Test alert message template formatting with various placeholders."""
        vehicle = Vehicle(
            plat_num_extid="70",
            plat_num="88888",
            veh_need=True,
            veh_class="حافلة"
        )
        session.add(vehicle)
        
        rule = AlertRule(
            rule_name="اختبار الرسالة",
            description="اختبار تنسيق الرسالة",
            is_active=True,
            alert_priority=AlertPriority.medium,
            vehicle_classes=["حافلة"],
            check_veh_need=True,
            alert_message_template="تنبيه: مركبة {plate_number} من نوع {vehicle_class} في الكاميرا {camera_number} في {timestamp}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        timestamp = datetime.utcnow()
        anpr_data = ANPRData(
            plate_number="70-88888",
            cam_number=7,
            detection_timestamp=timestamp,
            confidence=0.91
        )
        session.add(anpr_data)
        session.commit()
        
        processor = AlertProcessor(session)
        generated_alerts = processor.process_anpr_detection(anpr_data)
        
        assert len(generated_alerts) == 1
        alert = generated_alerts[0]
        
        # Verify message contains formatted content
        assert "70-88888" in alert.alert_message
        assert "حافلة" in alert.alert_message  
        assert "7" in alert.alert_message

    def test_concurrent_anpr_processing(self, session: Session):
        """Test processing multiple ANPR detections concurrently."""
        # Create vehicles
        vehicles = []
        for i in range(5):
            vehicle = Vehicle(
                plat_num_extid=str(80 + i),
                plat_num=str(10000 + i),
                veh_need=True,
                veh_class="سيارة"
            )
            vehicles.append(vehicle)
            session.add(vehicle)
        
        # Create rule
        rule = AlertRule(
            rule_name="معالجة متزامنة",
            description="اختبار المعالجة المتزامنة",
            is_active=True,
            alert_priority=AlertPriority.high,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="متزامن: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        session.add(rule)
        session.commit()
        
        # Create multiple ANPR detections
        anpr_detections = []
        base_time = datetime.utcnow()
        
        for i, vehicle in enumerate(vehicles):
            anpr_data = ANPRData(
                plate_number=f"{vehicle.plat_num_extid}-{vehicle.plat_num}",
                cam_number=i + 1,
                detection_timestamp=base_time + timedelta(seconds=i),
                confidence=0.90 + (i * 0.01)
            )
            anpr_detections.append(anpr_data)
            session.add(anpr_data)
        
        session.commit()
        
        # Process all detections
        processor = AlertProcessor(session)
        all_generated_alerts = []
        
        for anpr_data in anpr_detections:
            alerts = processor.process_anpr_detection(anpr_data)
            all_generated_alerts.extend(alerts)
        
        # Verify all detections generated alerts
        assert len(all_generated_alerts) == 5
        
        # Verify unique cameras and plates
        cameras = {alert.camera_number for alert in all_generated_alerts}
        plates = {alert.plate_number for alert in all_generated_alerts}
        
        assert len(cameras) == 5
        assert len(plates) == 5

    def test_alert_processor_error_handling(self, session: Session):
        """Test error handling in alert processor."""
        processor = AlertProcessor(session)
        
        # Test with invalid ANPR data
        invalid_anpr = ANPRData(
            plate_number="",  # Empty plate
            cam_number=0,
            detection_timestamp=datetime.utcnow()
        )
        session.add(invalid_anpr)
        session.commit()
        
        # Should handle gracefully without crashing
        try:
            alerts = processor.process_anpr_detection(invalid_anpr)
            assert isinstance(alerts, list)
        except Exception as e:
            pytest.fail(f"AlertProcessor should handle invalid data gracefully: {e}")

    def test_alert_processor_performance(self, session: Session):
        """Test alert processor performance with realistic data volume."""
        # Create multiple vehicles and rules for performance testing
        vehicles = []
        for i in range(20):
            vehicle = Vehicle(
                plat_num_extid=str(100 + i),
                plat_num=str(20000 + i),
                veh_need=i % 3 == 0,  # 1/3 are wanted
                veh_class="سيارة" if i % 2 == 0 else "شاحنة"
            )
            vehicles.append(vehicle)
            session.add(vehicle)
        
        # Create multiple rules
        rules = []
        rule1 = AlertRule(
            rule_name="أداء - مطلوبة",
            description="للمركبات المطلوبة",
            is_active=True,
            alert_priority=AlertPriority.critical,
            vehicle_classes=[],
            check_veh_need=True,
            alert_message_template="مطلوبة: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        
        rule2 = AlertRule(
            rule_name="أداء - السيارات",
            description="لجميع السيارات",
            is_active=True,
            alert_priority=AlertPriority.medium,
            vehicle_classes=["سيارة"],
            check_veh_need=False,
            alert_message_template="سيارة: {plate_number}",
            notification_channels=["dashboard"],
            created_by="00000000-0000-0000-0000-000000000001"
        )
        
        session.add(rule1)
        session.add(rule2)
        session.commit()
        
        # Create ANPR detection
        test_vehicle = vehicles[0]  # First vehicle (wanted car)
        anpr_data = ANPRData(
            plate_number=f"{test_vehicle.plat_num_extid}-{test_vehicle.plat_num}",
            cam_number=1,
            detection_timestamp=datetime.utcnow(),
            confidence=0.95
        )
        session.add(anpr_data)
        session.commit()
        
        # Test processing time
        import time
        processor = AlertProcessor(session)
        
        start_time = time.time()
        generated_alerts = processor.process_anpr_detection(anpr_data)
        processing_time = time.time() - start_time
        
        # Performance assertions
        assert processing_time < 5.0  # Should process within 5 seconds
        assert len(generated_alerts) >= 1  # Should generate at least one alert
        
        # Verify alerts were generated correctly
        for alert in generated_alerts:
            assert alert.plate_number == f"{test_vehicle.plat_num_extid}-{test_vehicle.plat_num}"
            assert alert.vehicle_id == test_vehicle.id 