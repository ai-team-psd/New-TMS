"""
Tests for maintenance-related database models in the TMS system.

This module tests:
- UserRole enum with maintenance role
- RoadMaintenance model functionality
- MaintenanceUpdate model functionality
- Model relationships and constraints
- Model validation and business logic
"""

import uuid
from datetime import datetime, timedelta
from typing import Any, Dict

import pytest
from sqlmodel import Session, select

from app.models.models import (
    User,
    UserCreate,
    UserRole,
    Roads,
    RoadMaintenance,
    MaintenanceUpdate,
    MaintenanceStatus,
    MaintenancePriority,
    MaintenanceType,
)
from app.tests.utils.utils import random_email, random_lower_string
from app import crud


class TestUserRoleEnum:
    """Test UserRole enum functionality."""

    def test_maintenance_role_exists(self) -> None:
        """Test that maintenance role exists in UserRole enum."""
        assert UserRole.maintenance in UserRole
        assert UserRole.maintenance.value == "maintenance"

    def test_all_user_roles(self) -> None:
        """Test all expected user roles are available."""
        expected_roles = {
            UserRole.admin,
            UserRole.user,
            UserRole.accident,
            UserRole.camera,
            UserRole.road,
            UserRole.vehicle,
            UserRole.ai_surveillance,
            UserRole.maintenance,
        }
        
        actual_roles = set(UserRole)
        assert expected_roles == actual_roles

    def test_user_role_string_values(self) -> None:
        """Test string values of user roles."""
        role_values = {
            UserRole.admin: "admin",
            UserRole.user: "user",
            UserRole.accident: "accident",
            UserRole.camera: "camera",
            UserRole.road: "road",
            UserRole.vehicle: "vehicle",
            UserRole.ai_surveillance: "ai_surveillance",
            UserRole.maintenance: "maintenance",
        }
        
        for role, expected_value in role_values.items():
            assert role.value == expected_value


class TestMaintenanceEnums:
    """Test maintenance-related enums."""

    def test_maintenance_status_enum(self) -> None:
        """Test MaintenanceStatus enum values."""
        expected_statuses = [
            MaintenanceStatus.scheduled,
            MaintenanceStatus.in_progress,
            MaintenanceStatus.completed,
            MaintenanceStatus.cancelled,
            MaintenanceStatus.pending_approval,
            MaintenanceStatus.delayed,
        ]
        
        actual_statuses = list(MaintenanceStatus)
        assert set(expected_statuses) == set(actual_statuses)

    def test_maintenance_priority_enum(self) -> None:
        """Test MaintenancePriority enum values."""
        expected_priorities = [
            MaintenancePriority.low,
            MaintenancePriority.medium,
            MaintenancePriority.high,
            MaintenancePriority.urgent,
            MaintenancePriority.emergency,
        ]
        
        actual_priorities = list(MaintenancePriority)
        assert set(expected_priorities) == set(actual_priorities)

    def test_maintenance_type_enum(self) -> None:
        """Test MaintenanceType enum values."""
        expected_types = [
            MaintenanceType.routine,
            MaintenanceType.preventive,
            MaintenanceType.corrective,
            MaintenanceType.emergency,
            MaintenanceType.resurfacing,
            MaintenanceType.pothole_repair,
            MaintenanceType.line_marking,
            MaintenanceType.sign_maintenance,
            MaintenanceType.drainage,
            MaintenanceType.bridge_repair,
        ]
        
        actual_types = list(MaintenanceType)
        assert set(expected_types) == set(actual_types)


class TestUserModelWithMaintenanceRole:
    """Test User model with maintenance role functionality."""

    def test_create_user_with_maintenance_role(self, db: Session) -> None:
        """Test creating a user with maintenance role."""
        email = random_email()
        password = random_lower_string()
        
        user_create = UserCreate(
            email=email,
            password=password,
            role=UserRole.maintenance,
            full_name="Maintenance Worker",
            is_active=True,
        )
        
        user = crud.create_user(session=db, user_create=user_create)
        
        assert user.email == email
        assert user.role == UserRole.maintenance
        assert user.full_name == "Maintenance Worker"
        assert user.is_active is True
        assert user.is_superuser is False
        assert user.id is not None

    def test_user_maintenance_role_persistence(self, db: Session) -> None:
        """Test that maintenance role persists in database."""
        email = random_email()
        password = random_lower_string()
        
        user_create = UserCreate(
            email=email,
            password=password,
            role=UserRole.maintenance,
        )
        
        user = crud.create_user(session=db, user_create=user_create)
        user_id = user.id
        
        # Retrieve user from database
        retrieved_user = db.get(User, user_id)
        assert retrieved_user is not None
        assert retrieved_user.role == UserRole.maintenance

    def test_user_maintenance_role_query(self, db: Session) -> None:
        """Test querying users by maintenance role."""
        # Create maintenance user
        maintenance_email = random_email()
        maintenance_user = crud.create_user(
            session=db,
            user_create=UserCreate(
                email=maintenance_email,
                password=random_lower_string(),
                role=UserRole.maintenance,
            ),
        )
        
        # Create regular user
        regular_email = random_email()
        regular_user = crud.create_user(
            session=db,
            user_create=UserCreate(
                email=regular_email,
                password=random_lower_string(),
                role=UserRole.user,
            ),
        )
        
        # Query maintenance users
        maintenance_users = db.exec(
            select(User).where(User.role == UserRole.maintenance)
        ).all()
        
        maintenance_emails = {user.email for user in maintenance_users}
        assert maintenance_email in maintenance_emails
        assert regular_email not in maintenance_emails


class TestRoadMaintenanceModel:
    """Test RoadMaintenance model functionality."""

    @pytest.fixture
    def sample_road(self, db: Session) -> Roads:
        """Create a sample road for testing."""
        road_data = {
            "road_name": "Test Highway",
            "start_location": "City A",
            "end_location": "City B",
            "distance": "50 km",
            "duration": "45 min",
            "duration_in_traffic": "60 min",
            "polyline": "sample_polyline_data",
        }
        road = Roads(**road_data)
        db.add(road)
        db.commit()
        db.refresh(road)
        return road

    @pytest.fixture
    def maintenance_user(self, db: Session) -> User:
        """Create a maintenance user for testing."""
        user_create = UserCreate(
            email=random_email(),
            password=random_lower_string(),
            role=UserRole.maintenance,
        )
        return crud.create_user(session=db, user_create=user_create)

    def test_create_road_maintenance(
        self, db: Session, sample_road: Roads, maintenance_user: User
    ) -> None:
        """Test creating a road maintenance record."""
        maintenance_data = {
            "road_id": sample_road.id,
            "maintenance_type": MaintenanceType.routine,
            "priority": MaintenancePriority.medium,
            "title": "Routine Road Inspection",
            "description": "Regular maintenance inspection",
            "planned_start_date": datetime.now() + timedelta(days=1),
            "planned_end_date": datetime.now() + timedelta(days=3),
            "estimated_cost": 5000.0,
            "contractor_name": "ABC Maintenance Co.",
            "assigned_to": maintenance_user.id,
            "maintenance_number": "MAINT-001",
        }
        
        maintenance = RoadMaintenance(**maintenance_data)
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        assert maintenance.id is not None
        assert maintenance.road_id == sample_road.id
        assert maintenance.maintenance_type == MaintenanceType.routine
        assert maintenance.priority == MaintenancePriority.medium
        assert maintenance.title == "Routine Road Inspection"
        assert maintenance.status == MaintenanceStatus.scheduled  # Default status
        assert maintenance.estimated_cost == 5000.0
        assert maintenance.assigned_to == maintenance_user.id

    def test_road_maintenance_default_values(
        self, db: Session, sample_road: Roads
    ) -> None:
        """Test default values for road maintenance."""
        maintenance = RoadMaintenance(
            road_id=sample_road.id,
            maintenance_type=MaintenanceType.routine,
            title="Test Maintenance",
            planned_start_date=datetime.now() + timedelta(days=1),
            maintenance_number="MAINT-DEFAULT",
        )
        
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        # Test default values
        assert maintenance.status == MaintenanceStatus.scheduled
        assert maintenance.priority == MaintenancePriority.medium
        assert maintenance.requires_follow_up is False
        assert maintenance.equipment_used == []
        assert maintenance.materials_used == {}
        assert maintenance.safety_measures == []
        assert maintenance.before_photos == []
        assert maintenance.after_photos == []

    def test_road_maintenance_relationships(
        self, db: Session, sample_road: Roads, maintenance_user: User
    ) -> None:
        """Test relationships in road maintenance model."""
        maintenance = RoadMaintenance(
            road_id=sample_road.id,
            maintenance_type=MaintenanceType.corrective,
            title="Relationship Test",
            planned_start_date=datetime.now() + timedelta(days=1),
            assigned_to=maintenance_user.id,
            maintenance_number="MAINT-REL",
        )
        
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        # Test road relationship
        assert maintenance.road is not None
        assert maintenance.road.id == sample_road.id
        assert maintenance.road.road_name == sample_road.road_name

    def test_road_maintenance_cost_validation(
        self, db: Session, sample_road: Roads
    ) -> None:
        """Test cost validation in road maintenance."""
        # Test valid cost
        maintenance = RoadMaintenance(
            road_id=sample_road.id,
            maintenance_type=MaintenanceType.routine,
            title="Cost Test",
            planned_start_date=datetime.now() + timedelta(days=1),
            estimated_cost=1000.0,
            actual_cost=950.0,
            maintenance_number="MAINT-COST",
        )
        
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        assert maintenance.estimated_cost == 1000.0
        assert maintenance.actual_cost == 950.0

    def test_road_maintenance_quality_rating(
        self, db: Session, sample_road: Roads
    ) -> None:
        """Test quality rating validation in road maintenance."""
        maintenance = RoadMaintenance(
            road_id=sample_road.id,
            maintenance_type=MaintenanceType.routine,
            title="Quality Test",
            planned_start_date=datetime.now() + timedelta(days=1),
            quality_rating=5,  # Should be between 1 and 5
            maintenance_number="MAINT-QUALITY",
        )
        
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        assert maintenance.quality_rating == 5


class TestMaintenanceUpdateModel:
    """Test MaintenanceUpdate model functionality."""

    @pytest.fixture
    def sample_maintenance(
        self, db: Session, sample_road: Roads, maintenance_user: User
    ) -> RoadMaintenance:
        """Create a sample maintenance record for testing."""
        maintenance = RoadMaintenance(
            road_id=sample_road.id,
            maintenance_type=MaintenanceType.routine,
            title="Sample Maintenance",
            planned_start_date=datetime.now() + timedelta(days=1),
            assigned_to=maintenance_user.id,
            maintenance_number="MAINT-SAMPLE",
        )
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        return maintenance

    @pytest.fixture
    def sample_road(self, db: Session) -> Roads:
        """Create a sample road for testing."""
        road_data = {
            "road_name": "Test Highway",
            "start_location": "City A",
            "end_location": "City B",
            "distance": "50 km",
            "duration": "45 min",
            "duration_in_traffic": "60 min",
            "polyline": "sample_polyline_data",
        }
        road = Roads(**road_data)
        db.add(road)
        db.commit()
        db.refresh(road)
        return road

    @pytest.fixture
    def maintenance_user(self, db: Session) -> User:
        """Create a maintenance user for testing."""
        user_create = UserCreate(
            email=random_email(),
            password=random_lower_string(),
            role=UserRole.maintenance,
        )
        return crud.create_user(session=db, user_create=user_create)

    def test_create_maintenance_update(
        self, db: Session, sample_maintenance: RoadMaintenance, maintenance_user: User
    ) -> None:
        """Test creating a maintenance update record."""
        update_data = {
            "maintenance_id": sample_maintenance.id,
            "update_type": "progress",
            "title": "Progress Update",
            "description": "Work is proceeding as planned",
            "progress_percentage": 50,
            "updated_by": maintenance_user.id,
            "photos": ["photo1.jpg", "photo2.jpg"],
            "next_steps": "Continue with the scheduled work",
        }
        
        update = MaintenanceUpdate(**update_data)
        db.add(update)
        db.commit()
        db.refresh(update)
        
        assert update.id is not None
        assert update.maintenance_id == sample_maintenance.id
        assert update.update_type == "progress"
        assert update.title == "Progress Update"
        assert update.progress_percentage == 50
        assert update.updated_by == maintenance_user.id
        assert update.photos == ["photo1.jpg", "photo2.jpg"]

    def test_maintenance_update_relationships(
        self, db: Session, sample_maintenance: RoadMaintenance, maintenance_user: User
    ) -> None:
        """Test relationships in maintenance update model."""
        update = MaintenanceUpdate(
            maintenance_id=sample_maintenance.id,
            update_type="issue",
            title="Issue Report",
            description="Encountered unexpected obstacle",
            updated_by=maintenance_user.id,
        )
        
        db.add(update)
        db.commit()
        db.refresh(update)
        
        # Test maintenance relationship
        assert update.maintenance is not None
        assert update.maintenance.id == sample_maintenance.id
        assert update.maintenance.title == sample_maintenance.title
        
        # Test user relationship
        assert update.user is not None
        assert update.user.id == maintenance_user.id
        assert update.user.role == UserRole.maintenance

    def test_maintenance_update_default_values(
        self, db: Session, sample_maintenance: RoadMaintenance, maintenance_user: User
    ) -> None:
        """Test default values for maintenance update."""
        update = MaintenanceUpdate(
            maintenance_id=sample_maintenance.id,
            update_type="completion",
            title="Completion Report",
            description="Maintenance completed successfully",
            updated_by=maintenance_user.id,
        )
        
        db.add(update)
        db.commit()
        db.refresh(update)
        
        # Test default values
        assert update.progress_percentage is None
        assert update.photos == []
        assert update.weather_impact is None
        assert update.delays_encountered is None
        assert update.next_steps is None

    def test_progress_percentage_validation(
        self, db: Session, sample_maintenance: RoadMaintenance, maintenance_user: User
    ) -> None:
        """Test progress percentage validation."""
        # Test valid progress percentage
        update = MaintenanceUpdate(
            maintenance_id=sample_maintenance.id,
            update_type="progress",
            title="Progress Test",
            description="Testing progress validation",
            updated_by=maintenance_user.id,
            progress_percentage=75,
        )
        
        db.add(update)
        db.commit()
        db.refresh(update)
        
        assert update.progress_percentage == 75


class TestMaintenanceModelQueries:
    """Test complex queries for maintenance models."""

    @pytest.fixture
    def setup_maintenance_data(
        self, db: Session
    ) -> tuple[Roads, User, list[RoadMaintenance]]:
        """Set up test data with multiple maintenance records."""
        # Create road
        road = Roads(
            road_name="Query Test Highway",
            start_location="Start City",
            end_location="End City",
            distance="100 km",
            duration="90 min",
            duration_in_traffic="120 min",
            polyline="query_test_polyline",
        )
        db.add(road)
        db.commit()
        db.refresh(road)
        
        # Create maintenance user
        user = crud.create_user(
            session=db,
            user_create=UserCreate(
                email=random_email(),
                password=random_lower_string(),
                role=UserRole.maintenance,
            ),
        )
        
        # Create multiple maintenance records
        maintenances = []
        statuses = [
            MaintenanceStatus.scheduled,
            MaintenanceStatus.in_progress,
            MaintenanceStatus.completed,
        ]
        priorities = [
            MaintenancePriority.low,
            MaintenancePriority.medium,
            MaintenancePriority.high,
        ]
        
        for i, (status, priority) in enumerate(zip(statuses, priorities)):
            maintenance = RoadMaintenance(
                road_id=road.id,
                maintenance_type=MaintenanceType.routine,
                priority=priority,
                status=status,
                title=f"Test Maintenance {i+1}",
                planned_start_date=datetime.now() + timedelta(days=i+1),
                assigned_to=user.id,
                maintenance_number=f"MAINT-QUERY-{i+1:03d}",
            )
            db.add(maintenance)
            maintenances.append(maintenance)
        
        db.commit()
        for maintenance in maintenances:
            db.refresh(maintenance)
        
        return road, user, maintenances

    def test_query_maintenance_by_status(
        self, db: Session, setup_maintenance_data: tuple[Roads, User, list[RoadMaintenance]]
    ) -> None:
        """Test querying maintenance records by status."""
        road, user, maintenances = setup_maintenance_data
        
        # Query by status
        in_progress_maintenance = db.exec(
            select(RoadMaintenance).where(
                RoadMaintenance.status == MaintenanceStatus.in_progress
            )
        ).all()
        
        assert len(in_progress_maintenance) >= 1
        for maintenance in in_progress_maintenance:
            assert maintenance.status == MaintenanceStatus.in_progress

    def test_query_maintenance_by_priority(
        self, db: Session, setup_maintenance_data: tuple[Roads, User, list[RoadMaintenance]]
    ) -> None:
        """Test querying maintenance records by priority."""
        road, user, maintenances = setup_maintenance_data
        
        # Query high priority maintenance
        high_priority_maintenance = db.exec(
            select(RoadMaintenance).where(
                RoadMaintenance.priority == MaintenancePriority.high
            )
        ).all()
        
        assert len(high_priority_maintenance) >= 1
        for maintenance in high_priority_maintenance:
            assert maintenance.priority == MaintenancePriority.high

    def test_query_maintenance_by_assigned_user(
        self, db: Session, setup_maintenance_data: tuple[Roads, User, list[RoadMaintenance]]
    ) -> None:
        """Test querying maintenance records by assigned user."""
        road, user, maintenances = setup_maintenance_data
        
        # Query maintenance assigned to user
        user_maintenance = db.exec(
            select(RoadMaintenance).where(RoadMaintenance.assigned_to == user.id)
        ).all()
        
        assert len(user_maintenance) >= 3  # We created 3 maintenance records
        for maintenance in user_maintenance:
            assert maintenance.assigned_to == user.id

    def test_query_maintenance_by_date_range(
        self, db: Session, setup_maintenance_data: tuple[Roads, User, list[RoadMaintenance]]
    ) -> None:
        """Test querying maintenance records by date range."""
        road, user, maintenances = setup_maintenance_data
        
        # Query maintenance in the next week
        start_date = datetime.now()
        end_date = datetime.now() + timedelta(days=7)
        
        upcoming_maintenance = db.exec(
            select(RoadMaintenance).where(
                RoadMaintenance.planned_start_date.between(start_date, end_date)
            )
        ).all()
        
        assert len(upcoming_maintenance) >= 3
        for maintenance in upcoming_maintenance:
            assert start_date <= maintenance.planned_start_date <= end_date 