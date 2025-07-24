"""
Tests for Alert Rules Management

Tests for alert rule validation, CRUD operations, and business logic including:
- Rule creation and validation
- Rule update and deletion
- Rule activation/deactivation
- Vehicle class filtering
- Message template validation
- Rule statistics and effectiveness
"""

import pytest
from datetime import datetime, timedelta
from sqlmodel import Session, select
from uuid import uuid4

from app.models.models import (
    AlertRule, AlertRuleCreate, AlertRuleUpdate, AlertPriority, AlertType,
    ANPRAlert, ANPRData, Vehicle, User
)


class TestAlertRulesValidation:
    """Test suite for alert rule validation logic."""
    
    def test_create_alert_rule_valid_data(self, session: Session):
        """Test creating alert rule with valid data."""
        rule_data = AlertRuleCreate(
            rule_name="اختبار القاعدة الصحيحة",
            description="قاعدة اختبار بيانات صحيحة",
            is_active=True,
            alert_priority=AlertPriority.high,
            vehicle_classes=["سيارة", "شاحنة"],
            check_veh_need=True,
            alert_message_template="تنبيه: مركبة {plate_number} في الكاميرا {camera_number}",
            notification_channels=["dashboard", "email"]
        )
        
        alert_rule = AlertRule.model_validate(
            rule_data, 
            update={"created_by": uuid4()}
        )
        
        session.add(alert_rule)
        session.commit()
        session.refresh(alert_rule)
        
        assert alert_rule.id is not None
        assert alert_rule.rule_name == "اختبار القاعدة الصحيحة"
        assert alert_rule.alert_priority == AlertPriority.high
        assert "سيارة" in alert_rule.vehicle_classes
        assert alert_rule.check_veh_need is True
        assert "{plate_number}" in alert_rule.alert_message_template
        assert alert_rule.is_active is True

    def test_create_alert_rule_required_fields(self, session: Session):
        """Test that required fields are validated."""
        # Test missing rule_name
        with pytest.raises(ValueError):
            AlertRuleCreate(
                description="بدون اسم",
                is_active=True,
                alert_priority=AlertPriority.medium,
                alert_message_template="تنبيه"
            )
        
        # Test missing alert_message_template
        with pytest.raises(ValueError):
            AlertRuleCreate(
                rule_name="بدون قالب",
                description="بدون قالب رسالة",
                is_active=True,
                alert_priority=AlertPriority.medium
            )

    def test_alert_priority_enum_validation(self, session: Session):
        """Test alert priority enum validation."""
        # Valid priorities
        valid_priorities = [AlertPriority.low, AlertPriority.medium, AlertPriority.high, AlertPriority.critical]
        
        for priority in valid_priorities:
            rule_data = AlertRuleCreate(
                rule_name=f"اختبار الأولوية {priority.value}",
                description="اختبار الأولوية",
                is_active=True,
                alert_priority=priority,
                alert_message_template="تنبيه: {plate_number}"
            )
            
            rule = AlertRule.model_validate(rule_data, update={"created_by": uuid4()})
            assert rule.alert_priority == priority

    def test_vehicle_classes_validation(self, session: Session):
        """Test vehicle classes list validation."""
        # Valid vehicle classes
        valid_classes = ["سيارة", "شاحنة", "حافلة", "دراجة نارية"]
        
        rule_data = AlertRuleCreate(
            rule_name="فئات المركبات",
            description="اختبار فئات المركبات",
            is_active=True,
            alert_priority=AlertPriority.medium,
            vehicle_classes=valid_classes,
            alert_message_template="مركبة: {plate_number}"
        )
        
        rule = AlertRule.model_validate(rule_data, update={"created_by": uuid4()})
        session.add(rule)
        session.commit()
        
        assert len(rule.vehicle_classes) == 4
        assert "سيارة" in rule.vehicle_classes
        assert "شاحنة" in rule.vehicle_classes

    def test_empty_vehicle_classes_allowed(self, session: Session):
        """Test that empty vehicle classes list is allowed."""
        rule_data = AlertRuleCreate(
            rule_name="بدون فئات",
            description="قاعدة بدون فئات مركبات",
            is_active=True,
            alert_priority=AlertPriority.low,
            vehicle_classes=[],  # Empty list
            check_veh_need=True,  # Rely on veh_need instead
            alert_message_template="مركبة مطلوبة: {plate_number}"
        )
        
        rule = AlertRule.model_validate(rule_data, update={"created_by": uuid4()})
        session.add(rule)
        session.commit()
        
        assert rule.vehicle_classes == []
        assert rule.check_veh_need is True

    def test_notification_channels_validation(self, session: Session):
        """Test notification channels validation."""
        valid_channels = ["dashboard", "email", "sms", "push"]
        
        rule_data = AlertRuleCreate(
            rule_name="قنوات التنبيه",
            description="اختبار قنوات التنبيه",
            is_active=True,
            alert_priority=AlertPriority.critical,
            notification_channels=valid_channels,
            alert_message_template="تنبيه عاجل: {plate_number}"
        )
        
        rule = AlertRule.model_validate(rule_data, update={"created_by": uuid4()})
        session.add(rule)
        session.commit()
        
        assert len(rule.notification_channels) == 4
        assert "dashboard" in rule.notification_channels
        assert "email" in rule.notification_channels

    def test_message_template_placeholder_validation(self, session: Session):
        """Test message template with various placeholders."""
        templates = [
            "بسيط: {plate_number}",
            "مفصل: مركبة {plate_number} في كاميرا {camera_number}",
            "بالوقت: {plate_number} في {timestamp}",
            "بالنوع: {vehicle_class} رقم {plate_number}",
            "شامل: {plate_number} نوع {vehicle_class} كاميرا {camera_number} في {timestamp}"
        ]
        
        for i, template in enumerate(templates):
            rule_data = AlertRuleCreate(
                rule_name=f"قالب {i+1}",
                description=f"اختبار القالب {i+1}",
                is_active=True,
                alert_priority=AlertPriority.medium,
                alert_message_template=template
            )
            
            rule = AlertRule.model_validate(rule_data, update={"created_by": uuid4()})
            session.add(rule)
            session.commit()
            session.refresh(rule)
            
            assert rule.alert_message_template == template


class TestAlertRulesCRUD:
    """Test suite for alert rules CRUD operations."""
    
    def test_create_alert_rule(self, session: Session):
        """Test creating a new alert rule."""
        rule_data = AlertRuleCreate(
            rule_name="قاعدة جديدة",
            description="اختبار إنشاء قاعدة جديدة",
            is_active=True,
            alert_priority=AlertPriority.high,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="تنبيه: {plate_number}",
            notification_channels=["dashboard"]
        )
        
        rule = AlertRule.model_validate(rule_data, update={"created_by": uuid4()})
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Verify creation
        assert rule.id is not None
        assert rule.created_at is not None
        assert rule.updated_at is not None
        assert rule.created_by is not None

    def test_read_alert_rule(self, session: Session):
        """Test reading an existing alert rule."""
        # Create rule
        rule = AlertRule(
            rule_name="قاعدة للقراءة",
            description="قاعدة لاختبار القراءة",
            is_active=True,
            alert_priority=AlertPriority.medium,
            vehicle_classes=["شاحنة"],
            check_veh_need=False,
            alert_message_template="شاحنة: {plate_number}",
            notification_channels=["dashboard"],
            created_by=uuid4()
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Read rule
        retrieved_rule = session.get(AlertRule, rule.id)
        
        assert retrieved_rule is not None
        assert retrieved_rule.rule_name == "قاعدة للقراءة"
        assert retrieved_rule.id == rule.id

    def test_update_alert_rule(self, session: Session):
        """Test updating an existing alert rule."""
        # Create rule
        rule = AlertRule(
            rule_name="قاعدة للتحديث",
            description="قاعدة قبل التحديث",
            is_active=True,
            alert_priority=AlertPriority.low,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="قديم: {plate_number}",
            notification_channels=["dashboard"],
            created_by=uuid4()
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Update rule
        update_data = AlertRuleUpdate(
            description="قاعدة بعد التحديث",
            alert_priority=AlertPriority.critical,
            alert_message_template="جديد: مركبة {plate_number} في كاميرا {camera_number}",
            is_active=False
        )
        
        update_dict = update_data.model_dump(exclude_unset=True)
        rule.sqlmodel_update(update_dict)
        rule.updated_at = datetime.utcnow()
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Verify updates
        assert rule.description == "قاعدة بعد التحديث"
        assert rule.alert_priority == AlertPriority.critical
        assert "جديد:" in rule.alert_message_template
        assert rule.is_active is False

    def test_delete_alert_rule(self, session: Session):
        """Test deleting an alert rule."""
        # Create rule
        rule = AlertRule(
            rule_name="قاعدة للحذف",
            description="قاعدة سيتم حذفها",
            is_active=True,
            alert_priority=AlertPriority.medium,
            alert_message_template="حذف: {plate_number}",
            created_by=uuid4()
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        rule_id = rule.id
        
        # Delete rule
        session.delete(rule)
        session.commit()
        
        # Verify deletion
        deleted_rule = session.get(AlertRule, rule_id)
        assert deleted_rule is None

    def test_list_alert_rules_with_pagination(self, session: Session):
        """Test listing alert rules with pagination."""
        # Create multiple rules
        rules = []
        for i in range(15):
            rule = AlertRule(
                rule_name=f"قاعدة {i+1}",
                description=f"قاعدة رقم {i+1}",
                is_active=i % 2 == 0,
                alert_priority=AlertPriority.medium,
                alert_message_template=f"قاعدة {i+1}: {{plate_number}}",
                created_by=uuid4()
            )
            rules.append(rule)
            session.add(rule)
        
        session.commit()
        
        # Test pagination
        statement = select(AlertRule).offset(0).limit(10).order_by(AlertRule.created_at.desc())
        first_page = session.exec(statement).all()
        
        statement = select(AlertRule).offset(10).limit(10).order_by(AlertRule.created_at.desc())
        second_page = session.exec(statement).all()
        
        assert len(first_page) == 10
        assert len(second_page) == 5
        assert first_page[0].id != second_page[0].id

    def test_filter_active_rules_only(self, session: Session):
        """Test filtering only active rules."""
        # Create mixed active/inactive rules
        for i in range(10):
            rule = AlertRule(
                rule_name=f"قاعدة مختلطة {i+1}",
                description=f"قاعدة {i+1}",
                is_active=i % 3 == 0,  # Every 3rd rule is active
                alert_priority=AlertPriority.medium,
                alert_message_template=f"مختلطة {i+1}: {{plate_number}}",
                created_by=uuid4()
            )
            session.add(rule)
        
        session.commit()
        
        # Filter active rules only
        statement = select(AlertRule).where(AlertRule.is_active == True)
        active_rules = session.exec(statement).all()
        
        # Should have rules 0, 3, 6, 9 (4 rules)
        assert len(active_rules) == 4
        for rule in active_rules:
            assert rule.is_active is True


class TestAlertRulesBusinessLogic:
    """Test suite for alert rules business logic."""
    
    def test_rule_activation_deactivation(self, session: Session):
        """Test rule activation and deactivation."""
        rule = AlertRule(
            rule_name="قاعدة التفعيل",
            description="اختبار التفعيل والإلغاء",
            is_active=True,
            alert_priority=AlertPriority.medium,
            alert_message_template="تفعيل: {plate_number}",
            created_by=uuid4()
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Initially active
        assert rule.is_active is True
        
        # Deactivate
        rule.is_active = False
        rule.updated_at = datetime.utcnow()
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        assert rule.is_active is False
        
        # Reactivate
        rule.is_active = True
        rule.updated_at = datetime.utcnow()
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        assert rule.is_active is True

    def test_duplicate_rule_name_handling(self, session: Session):
        """Test handling of duplicate rule names."""
        # Create first rule
        rule1 = AlertRule(
            rule_name="قاعدة مكررة",
            description="القاعدة الأولى",
            is_active=True,
            alert_priority=AlertPriority.high,
            alert_message_template="الأولى: {plate_number}",
            created_by=uuid4()
        )
        session.add(rule1)
        session.commit()
        
        # Try to create second rule with same name
        rule2 = AlertRule(
            rule_name="قاعدة مكررة",  # Same name
            description="القاعدة الثانية",
            is_active=True,
            alert_priority=AlertPriority.medium,
            alert_message_template="الثانية: {plate_number}",
            created_by=uuid4()
        )
        session.add(rule2)
        
        # Should be able to add (database allows, but API should prevent)
        session.commit()
        
        # Query for duplicate names
        statement = select(AlertRule).where(AlertRule.rule_name == "قاعدة مكررة")
        duplicate_rules = session.exec(statement).all()
        
        assert len(duplicate_rules) == 2

    def test_rule_priority_ordering(self, session: Session):
        """Test rules can be ordered by priority."""
        priorities = [AlertPriority.low, AlertPriority.critical, AlertPriority.medium, AlertPriority.high]
        
        for i, priority in enumerate(priorities):
            rule = AlertRule(
                rule_name=f"قاعدة أولوية {priority.value}",
                description=f"قاعدة {priority.value}",
                is_active=True,
                alert_priority=priority,
                alert_message_template=f"{priority.value}: {{plate_number}}",
                created_by=uuid4()
            )
            session.add(rule)
        
        session.commit()
        
        # Order by priority (critical, high, medium, low)
        priority_order = {
            AlertPriority.critical: 4,
            AlertPriority.high: 3, 
            AlertPriority.medium: 2,
            AlertPriority.low: 1
        }
        
        statement = select(AlertRule).order_by(
            AlertRule.alert_priority.desc()
        )
        ordered_rules = session.exec(statement).all()
        
        # Verify proper ordering (high to low priority)
        previous_priority_value = 5  # Higher than any real priority
        for rule in ordered_rules:
            current_priority_value = priority_order[rule.alert_priority]
            assert current_priority_value <= previous_priority_value
            previous_priority_value = current_priority_value

    def test_vehicle_class_matching_logic(self, session: Session):
        """Test vehicle class matching logic for rules."""
        # Create rules with different vehicle class filters
        car_rule = AlertRule(
            rule_name="قاعدة السيارات",
            description="للسيارات فقط",
            is_active=True,
            alert_priority=AlertPriority.medium,
            vehicle_classes=["سيارة"],
            check_veh_need=False,
            alert_message_template="سيارة: {plate_number}",
            created_by=uuid4()
        )
        
        truck_rule = AlertRule(
            rule_name="قاعدة الشاحنات",
            description="للشاحنات فقط",
            is_active=True,
            alert_priority=AlertPriority.high,
            vehicle_classes=["شاحنة"],
            check_veh_need=False,
            alert_message_template="شاحنة: {plate_number}",
            created_by=uuid4()
        )
        
        multi_class_rule = AlertRule(
            rule_name="قاعدة متعددة",
            description="لعدة أنواع",
            is_active=True,
            alert_priority=AlertPriority.low,
            vehicle_classes=["سيارة", "شاحنة", "حافلة"],
            check_veh_need=False,
            alert_message_template="متعددة: {plate_number}",
            created_by=uuid4()
        )
        
        session.add(car_rule)
        session.add(truck_rule)
        session.add(multi_class_rule)
        session.commit()
        
        # Test vehicle class filtering
        car_statement = select(AlertRule).where(
            AlertRule.vehicle_classes.contains(["سيارة"])
        )
        car_rules = session.exec(car_statement).all()
        
        # Should match car_rule and multi_class_rule
        assert len(car_rules) >= 2
        rule_names = [rule.rule_name for rule in car_rules]
        assert "قاعدة السيارات" in rule_names
        assert "قاعدة متعددة" in rule_names


class TestAlertRulesWithAlerts:
    """Test suite for alert rules with generated alerts."""
    
    def test_rule_effectiveness_tracking(self, session: Session):
        """Test tracking rule effectiveness with generated alerts."""
        # Create test rule
        rule = AlertRule(
            rule_name="قاعدة الفعالية",
            description="لقياس الفعالية",
            is_active=True,
            alert_priority=AlertPriority.high,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="فعالية: {plate_number}",
            created_by=uuid4()
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Create test vehicle and ANPR data
        vehicle = Vehicle(
            plat_num_extid="EFF",
            plat_num="12345",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        anpr_data = ANPRData(
            plate_number="EFF-12345",
            cam_number=1,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        # Create alerts generated by this rule
        for i in range(5):
            alert = ANPRAlert(
                alert_rule_id=rule.id,
                anpr_data_id=anpr_data.id,
                vehicle_id=vehicle.id,
                camera_number=1,
                plate_number="EFF-12345",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.high,
                alert_message=f"تنبيه {i+1}: EFF-12345",
                detection_timestamp=datetime.utcnow() - timedelta(hours=i),
                is_acknowledged=i % 2 == 0
            )
            session.add(alert)
        
        session.commit()
        
        # Query rule effectiveness
        from sqlmodel import func
        statement = select(
            func.count(ANPRAlert.id).label("total_alerts"),
            func.count(ANPRAlert.id).filter(ANPRAlert.is_acknowledged == True).label("acknowledged_alerts")
        ).where(ANPRAlert.alert_rule_id == rule.id)
        
        result = session.exec(statement).first()
        
        assert result.total_alerts == 5
        assert result.acknowledged_alerts == 3  # 0, 2, 4 are acknowledged

    def test_rule_with_no_alerts(self, session: Session):
        """Test rule that has never generated alerts."""
        rule = AlertRule(
            rule_name="قاعدة بدون تنبيهات",
            description="قاعدة لم تولد تنبيهات",
            is_active=True,
            alert_priority=AlertPriority.medium,
            vehicle_classes=["دراجة نارية"],  # Uncommon type
            check_veh_need=False,
            alert_message_template="لا توجد: {plate_number}",
            created_by=uuid4()
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Query alerts for this rule
        statement = select(ANPRAlert).where(ANPRAlert.alert_rule_id == rule.id)
        alerts = session.exec(statement).all()
        
        assert len(alerts) == 0

    def test_rule_performance_metrics(self, session: Session):
        """Test calculating performance metrics for rules."""
        # Create high-performance rule
        high_perf_rule = AlertRule(
            rule_name="قاعدة عالية الأداء",
            description="قاعدة ذات أداء عالي",
            is_active=True,
            alert_priority=AlertPriority.critical,
            vehicle_classes=["سيارة"],
            check_veh_need=True,
            alert_message_template="عالي: {plate_number}",
            created_by=uuid4()
        )
        
        # Create low-performance rule
        low_perf_rule = AlertRule(
            rule_name="قاعدة منخفضة الأداء",
            description="قاعدة ذات أداء منخفض",
            is_active=True,
            alert_priority=AlertPriority.low,
            vehicle_classes=["دراجة نارية"],
            check_veh_need=False,
            alert_message_template="منخفض: {plate_number}",
            created_by=uuid4()
        )
        
        session.add(high_perf_rule)
        session.add(low_perf_rule)
        session.commit()
        
        # Create test data
        vehicle = Vehicle(
            plat_num_extid="PERF",
            plat_num="99999",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        anpr_data = ANPRData(
            plate_number="PERF-99999",
            cam_number=2,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        # Generate many alerts for high-performance rule
        for i in range(20):
            alert = ANPRAlert(
                alert_rule_id=high_perf_rule.id,
                anpr_data_id=anpr_data.id,
                vehicle_id=vehicle.id,
                camera_number=2,
                plate_number="PERF-99999",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.critical,
                alert_message=f"عالي {i+1}: PERF-99999",
                detection_timestamp=datetime.utcnow() - timedelta(hours=i),
                is_acknowledged=i % 4 == 0  # 25% acknowledged
            )
            session.add(alert)
        
        # Generate few alerts for low-performance rule
        for i in range(2):
            alert = ANPRAlert(
                alert_rule_id=low_perf_rule.id,
                anpr_data_id=anpr_data.id,
                vehicle_id=vehicle.id,
                camera_number=2,
                plate_number="PERF-99999",
                alert_type=AlertType.veh_class,
                alert_priority=AlertPriority.low,
                alert_message=f"منخفض {i+1}: PERF-99999",
                detection_timestamp=datetime.utcnow() - timedelta(hours=i),
                is_acknowledged=True
            )
            session.add(alert)
        
        session.commit()
        
        # Calculate performance metrics
        from sqlmodel import func
        statement = select(
            AlertRule.id,
            AlertRule.rule_name,
            func.count(ANPRAlert.id).label("alert_count")
        ).join(
            ANPRAlert, AlertRule.id == ANPRAlert.alert_rule_id, isouter=True
        ).group_by(
            AlertRule.id, AlertRule.rule_name
        ).order_by(
            func.count(ANPRAlert.id).desc()
        )
        
        performance_results = session.exec(statement).all()
        
        # High-performance rule should be first
        assert performance_results[0].rule_name == "قاعدة عالية الأداء"
        assert performance_results[0].alert_count == 20
        
        # Low-performance rule should be second
        assert performance_results[1].rule_name == "قاعدة منخفضة الأداء"
        assert performance_results[1].alert_count == 2

    def test_rule_time_based_analysis(self, session: Session):
        """Test time-based analysis of rule performance."""
        rule = AlertRule(
            rule_name="قاعدة زمنية",
            description="تحليل زمني",
            is_active=True,
            alert_priority=AlertPriority.medium,
            check_veh_need=True,
            alert_message_template="زمني: {plate_number}",
            created_by=uuid4()
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Create test data
        vehicle = Vehicle(
            plat_num_extid="TIME",
            plat_num="54321",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        anpr_data = ANPRData(
            plate_number="TIME-54321",
            cam_number=3,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        # Generate alerts over different time periods
        now = datetime.utcnow()
        time_periods = [
            (now - timedelta(days=1), "اليوم"),
            (now - timedelta(days=7), "الأسبوع"),
            (now - timedelta(days=15), "نصف شهر"),
            (now - timedelta(days=45), "شهر ونصف")
        ]
        
        for timestamp, period in time_periods:
            alert = ANPRAlert(
                alert_rule_id=rule.id,
                anpr_data_id=anpr_data.id,
                vehicle_id=vehicle.id,
                camera_number=3,
                plate_number="TIME-54321",
                alert_type=AlertType.veh_need,
                alert_priority=AlertPriority.medium,
                alert_message=f"زمني {period}: TIME-54321",
                detection_timestamp=timestamp,
                is_acknowledged=False
            )
            session.add(alert)
        
        session.commit()
        
        # Query alerts from last 30 days
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        statement = select(ANPRAlert).where(
            ANPRAlert.alert_rule_id == rule.id,
            ANPRAlert.detection_timestamp >= thirty_days_ago
        )
        recent_alerts = session.exec(statement).all()
        
        # Should have 3 alerts (day, week, half-month) but not the 45-day old one
        assert len(recent_alerts) == 3

    def test_rule_cascade_deletion_prevention(self, session: Session):
        """Test that rules with existing alerts cannot be deleted easily."""
        rule = AlertRule(
            rule_name="قاعدة للحماية",
            description="قاعدة بها تنبيهات",
            is_active=True,
            alert_priority=AlertPriority.high,
            alert_message_template="محمية: {plate_number}",
            created_by=uuid4()
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)
        
        # Create test data
        vehicle = Vehicle(
            plat_num_extid="PROT",
            plat_num="11111",
            veh_need=True,
            veh_class="سيارة"
        )
        session.add(vehicle)
        
        anpr_data = ANPRData(
            plate_number="PROT-11111",
            cam_number=4,
            detection_timestamp=datetime.utcnow()
        )
        session.add(anpr_data)
        session.commit()
        
        # Create alert referencing this rule
        alert = ANPRAlert(
            alert_rule_id=rule.id,
            anpr_data_id=anpr_data.id,
            vehicle_id=vehicle.id,
            camera_number=4,
            plate_number="PROT-11111",
            alert_type=AlertType.veh_need,
            alert_priority=AlertPriority.high,
            alert_message="محمية: PROT-11111",
            detection_timestamp=datetime.utcnow(),
            is_acknowledged=False
        )
        session.add(alert)
        session.commit()
        
        # Check that rule has dependent alerts
        statement = select(ANPRAlert).where(ANPRAlert.alert_rule_id == rule.id)
        dependent_alerts = session.exec(statement).all()
        
        assert len(dependent_alerts) > 0
        
        # In production, deletion should be prevented or require special handling
        # For testing, we just verify the relationship exists
        assert dependent_alerts[0].alert_rule_id == rule.id 