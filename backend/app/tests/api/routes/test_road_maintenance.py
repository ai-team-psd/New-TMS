"""
Tests for road maintenance operations in the TMS system.

This module tests:
- Road maintenance CRUD operations
- Maintenance status and priority handling
- Permission controls for maintenance operations
- Integration with maintenance user role
"""

import uuid
from datetime import datetime, timedelta
from typing import Any, Dict

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app import crud
from app.core.config import settings
from app.models.models import (
    User,
    UserCreate,
    UserRole,
    Roads,
    RoadMaintenance,
    MaintenanceStatus,
    MaintenancePriority,
    MaintenanceType,
)
from app.tests.utils.utils import random_email, random_lower_string


class TestRoadMaintenanceFixtures:
    """Test fixtures for road maintenance operations."""

    @pytest.fixture
    def maintenance_user(self, db: Session) -> User:
        """Create a maintenance user for testing."""
        email = random_email()
        password = random_lower_string()
        user_in = UserCreate(
            email=email,
            password=password,
            role=UserRole.maintenance,
            is_active=True,
        )
        return crud.create_user(session=db, user_create=user_in)

    @pytest.fixture
    def road_user(self, db: Session) -> User:
        """Create a road user for testing."""
        email = random_email()
        password = random_lower_string()
        user_in = UserCreate(
            email=email,
            password=password,
            role=UserRole.road,
            is_active=True,
        )
        return crud.create_user(session=db, user_create=user_in)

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
    def maintenance_user_token_headers(
        self, client: TestClient, maintenance_user: User, db: Session
    ) -> dict[str, str]:
        """Get authentication headers for maintenance user."""
        from app.core.security import get_password_hash
        
        # Update the user's password in the database
        maintenance_user.hashed_password = get_password_hash("password")
        db.add(maintenance_user)
        db.commit()
        
        login_data = {
            "username": maintenance_user.email,
            "password": "password",
        }
        
        response = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
        tokens = response.json()
        access_token = tokens["access_token"]
        return {"Authorization": f"Bearer {access_token}"}


class TestMaintenanceEnums:
    """Test maintenance enum values and validation."""

    def test_maintenance_status_enum_values(self) -> None:
        """Test that all maintenance status values are available."""
        expected_statuses = {
            "scheduled", "in_progress", "completed", 
            "cancelled", "pending_approval", "delayed"
        }
        actual_statuses = {status.value for status in MaintenanceStatus}
        assert expected_statuses == actual_statuses

    def test_maintenance_priority_enum_values(self) -> None:
        """Test that all maintenance priority values are available."""
        expected_priorities = {"low", "medium", "high", "urgent", "emergency"}
        actual_priorities = {priority.value for priority in MaintenancePriority}
        assert expected_priorities == actual_priorities

    def test_maintenance_type_enum_values(self) -> None:
        """Test that all maintenance type values are available."""
        expected_types = {
            "routine", "preventive", "corrective", "emergency",
            "resurfacing", "pothole_repair", "line_marking",
            "sign_maintenance", "drainage", "bridge_repair"
        }
        actual_types = {mtype.value for mtype in MaintenanceType}
        assert expected_types == actual_types


class TestRoadMaintenanceCRUD:
    """Test CRUD operations for road maintenance."""

    def test_create_road_maintenance(
        self, 
        client: TestClient, 
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads,
        maintenance_user: User
    ) -> None:
        """Test creating a road maintenance record."""
        maintenance_data = {
            "road_id": str(sample_road.id),
            "maintenance_type": MaintenanceType.routine.value,
            "priority": MaintenancePriority.medium.value,
            "title": "Routine Road Inspection",
            "description": "Regular maintenance inspection of the highway",
            "planned_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "planned_end_date": (datetime.now() + timedelta(days=3)).isoformat(),
            "estimated_cost": 5000.0,
            "contractor_name": "ABC Maintenance Co.",
            "assigned_to": str(maintenance_user.id),
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=maintenance_user_token_headers,
            json=maintenance_data,
        )
        
        assert response.status_code == 200
        created_maintenance = response.json()
        assert created_maintenance["title"] == maintenance_data["title"]
        assert created_maintenance["maintenance_type"] == maintenance_data["maintenance_type"]
        assert created_maintenance["priority"] == maintenance_data["priority"]
        assert created_maintenance["status"] == MaintenanceStatus.scheduled.value

    def test_get_road_maintenance_list(
        self,
        client: TestClient,
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads,
        db: Session
    ) -> None:
        """Test retrieving list of road maintenance records."""
        # Create a maintenance record in the database
        maintenance_data = {
            "road_id": sample_road.id,
            "maintenance_type": MaintenanceType.routine,
            "priority": MaintenancePriority.medium,
            "title": "Test Maintenance",
            "description": "Test maintenance record",
            "planned_start_date": datetime.now() + timedelta(days=1),
            "maintenance_number": "MAINT-001",
        }
        
        maintenance = RoadMaintenance(**maintenance_data)
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        response = client.get(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=maintenance_user_token_headers,
        )
        
        assert response.status_code == 200
        maintenance_list = response.json()
        assert "data" in maintenance_list
        assert "count" in maintenance_list
        assert len(maintenance_list["data"]) >= 1

    def test_get_road_maintenance_by_id(
        self,
        client: TestClient,
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads,
        db: Session
    ) -> None:
        """Test retrieving a specific road maintenance record."""
        # Create a maintenance record
        maintenance_data = {
            "road_id": sample_road.id,
            "maintenance_type": MaintenanceType.routine,
            "priority": MaintenancePriority.high,
            "title": "Specific Test Maintenance",
            "description": "Specific test maintenance record",
            "planned_start_date": datetime.now() + timedelta(days=2),
            "maintenance_number": "MAINT-002",
        }
        
        maintenance = RoadMaintenance(**maintenance_data)
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        response = client.get(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance.id}",
            headers=maintenance_user_token_headers,
        )
        
        assert response.status_code == 200
        retrieved_maintenance = response.json()
        assert retrieved_maintenance["id"] == str(maintenance.id)
        assert retrieved_maintenance["title"] == maintenance_data["title"]
        assert retrieved_maintenance["priority"] == MaintenancePriority.high.value

    def test_update_road_maintenance(
        self,
        client: TestClient,
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads,
        db: Session
    ) -> None:
        """Test updating a road maintenance record."""
        # Create a maintenance record
        maintenance_data = {
            "road_id": sample_road.id,
            "maintenance_type": MaintenanceType.routine,
            "priority": MaintenancePriority.medium,
            "title": "Original Title",
            "description": "Original description",
            "planned_start_date": datetime.now() + timedelta(days=1),
            "maintenance_number": "MAINT-003",
        }
        
        maintenance = RoadMaintenance(**maintenance_data)
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        # Update the maintenance record
        update_data = {
            "title": "Updated Title",
            "priority": MaintenancePriority.high.value,
            "status": MaintenanceStatus.in_progress.value,
            "actual_start_date": datetime.now().isoformat(),
        }
        
        response = client.patch(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance.id}",
            headers=maintenance_user_token_headers,
            json=update_data,
        )
        
        assert response.status_code == 200
        updated_maintenance = response.json()
        assert updated_maintenance["title"] == update_data["title"]
        assert updated_maintenance["priority"] == update_data["priority"]
        assert updated_maintenance["status"] == update_data["status"]

    def test_delete_road_maintenance(
        self,
        client: TestClient,
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads,
        db: Session
    ) -> None:
        """Test deleting a road maintenance record."""
        # Create a maintenance record
        maintenance_data = {
            "road_id": sample_road.id,
            "maintenance_type": MaintenanceType.routine,
            "priority": MaintenancePriority.low,
            "title": "To Be Deleted",
            "description": "This record will be deleted",
            "planned_start_date": datetime.now() + timedelta(days=1),
            "maintenance_number": "MAINT-004",
        }
        
        maintenance = RoadMaintenance(**maintenance_data)
        db.add(maintenance)
        db.commit()
        maintenance_id = maintenance.id
        
        response = client.delete(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance_id}",
            headers=maintenance_user_token_headers,
        )
        
        assert response.status_code == 200
        
        # Verify deletion
        response = client.get(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance_id}",
            headers=maintenance_user_token_headers,
        )
        assert response.status_code == 404


class TestMaintenancePermissions:
    """Test permission controls for maintenance operations."""

    def test_regular_user_cannot_access_maintenance(
        self, client: TestClient, normal_user_token_headers: dict[str, str]
    ) -> None:
        """Test that regular users cannot access maintenance endpoints."""
        response = client.get(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=normal_user_token_headers,
        )
        
        assert response.status_code == 403

    def test_regular_user_cannot_create_maintenance(
        self,
        client: TestClient,
        normal_user_token_headers: dict[str, str],
        sample_road: Roads
    ) -> None:
        """Test that regular users cannot create maintenance records."""
        maintenance_data = {
            "road_id": str(sample_road.id),
            "maintenance_type": MaintenanceType.routine.value,
            "priority": MaintenancePriority.medium.value,
            "title": "Unauthorized Maintenance",
            "planned_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=normal_user_token_headers,
            json=maintenance_data,
        )
        
        assert response.status_code == 403

    def test_maintenance_user_can_access_all_operations(
        self,
        client: TestClient,
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads,
        db: Session
    ) -> None:
        """Test that maintenance users can perform all maintenance operations."""
        # Create
        maintenance_data = {
            "road_id": str(sample_road.id),
            "maintenance_type": MaintenanceType.corrective.value,
            "priority": MaintenancePriority.urgent.value,
            "title": "Full Access Test",
            "description": "Testing full access permissions",
            "planned_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "estimated_cost": 10000.0,
        }
        
        # Create maintenance record
        response = client.post(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=maintenance_user_token_headers,
            json=maintenance_data,
        )
        assert response.status_code == 200
        created_maintenance = response.json()
        maintenance_id = created_maintenance["id"]
        
        # Read
        response = client.get(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance_id}",
            headers=maintenance_user_token_headers,
        )
        assert response.status_code == 200
        
        # Update
        update_data = {"status": MaintenanceStatus.in_progress.value}
        response = client.patch(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance_id}",
            headers=maintenance_user_token_headers,
            json=update_data,
        )
        assert response.status_code == 200
        
        # Delete
        response = client.delete(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance_id}",
            headers=maintenance_user_token_headers,
        )
        assert response.status_code == 200


class TestMaintenanceStatusWorkflow:
    """Test maintenance status transitions and workflow."""

    def test_maintenance_status_progression(
        self,
        client: TestClient,
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads,
        db: Session
    ) -> None:
        """Test the typical maintenance status progression workflow."""
        # Create maintenance record
        maintenance_data = {
            "road_id": str(sample_road.id),
            "maintenance_type": MaintenanceType.preventive.value,
            "priority": MaintenancePriority.medium.value,
            "title": "Status Workflow Test",
            "description": "Testing status progression",
            "planned_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "planned_end_date": (datetime.now() + timedelta(days=5)).isoformat(),
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=maintenance_user_token_headers,
            json=maintenance_data,
        )
        assert response.status_code == 200
        maintenance = response.json()
        maintenance_id = maintenance["id"]
        
        # Initial status should be scheduled
        assert maintenance["status"] == MaintenanceStatus.scheduled.value
        
        # Progress to in_progress
        update_data = {
            "status": MaintenanceStatus.in_progress.value,
            "actual_start_date": datetime.now().isoformat(),
        }
        response = client.patch(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance_id}",
            headers=maintenance_user_token_headers,
            json=update_data,
        )
        assert response.status_code == 200
        updated_maintenance = response.json()
        assert updated_maintenance["status"] == MaintenanceStatus.in_progress.value
        
        # Complete the maintenance
        completion_data = {
            "status": MaintenanceStatus.completed.value,
            "actual_end_date": datetime.now().isoformat(),
            "completion_notes": "Maintenance completed successfully",
            "quality_rating": 5,
        }
        response = client.patch(
            f"{settings.API_V1_STR}/road-maintenance/{maintenance_id}",
            headers=maintenance_user_token_headers,
            json=completion_data,
        )
        assert response.status_code == 200
        completed_maintenance = response.json()
        assert completed_maintenance["status"] == MaintenanceStatus.completed.value
        assert completed_maintenance["completion_notes"] == completion_data["completion_notes"]

    def test_emergency_maintenance_priority(
        self,
        client: TestClient,
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads
    ) -> None:
        """Test emergency maintenance with high priority."""
        emergency_data = {
            "road_id": str(sample_road.id),
            "maintenance_type": MaintenanceType.emergency.value,
            "priority": MaintenancePriority.emergency.value,
            "title": "Emergency Road Repair",
            "description": "Critical pothole repair needed immediately",
            "planned_start_date": datetime.now().isoformat(),
            "planned_end_date": (datetime.now() + timedelta(hours=8)).isoformat(),
            "estimated_cost": 15000.0,
            "safety_measures": ["Road closure", "Traffic diversion", "Safety barriers"],
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=maintenance_user_token_headers,
            json=emergency_data,
        )
        
        assert response.status_code == 200
        emergency_maintenance = response.json()
        assert emergency_maintenance["priority"] == MaintenancePriority.emergency.value
        assert emergency_maintenance["maintenance_type"] == MaintenanceType.emergency.value


class TestMaintenanceValidation:
    """Test validation rules for maintenance operations."""

    def test_invalid_maintenance_data(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test validation of invalid maintenance data."""
        invalid_data = {
            "maintenance_type": "invalid_type",
            "priority": "invalid_priority",
            "title": "",  # Empty title should fail
            "planned_start_date": "invalid_date",
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=maintenance_user_token_headers,
            json=invalid_data,
        )
        
        assert response.status_code == 422  # Validation error

    def test_missing_required_fields(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that missing required fields are rejected."""
        incomplete_data = {
            "maintenance_type": MaintenanceType.routine.value,
            # Missing road_id, title, and planned_start_date
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=maintenance_user_token_headers,
            json=incomplete_data,
        )
        
        assert response.status_code == 422  # Validation error

    def test_cost_validation(
        self,
        client: TestClient,
        maintenance_user_token_headers: dict[str, str],
        sample_road: Roads
    ) -> None:
        """Test cost validation rules."""
        # Test negative cost
        negative_cost_data = {
            "road_id": str(sample_road.id),
            "maintenance_type": MaintenanceType.routine.value,
            "priority": MaintenancePriority.medium.value,
            "title": "Negative Cost Test",
            "planned_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "estimated_cost": -100.0,  # Negative cost should fail
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/road-maintenance/",
            headers=maintenance_user_token_headers,
            json=negative_cost_data,
        )
        
        assert response.status_code == 422  # Validation error


class TestMaintenanceDashboard:
    """Test maintenance dashboard functionality."""

    def test_maintenance_dashboard_access(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that maintenance users can access the dashboard."""
        response = client.get(
            f"{settings.API_V1_STR}/road-maintenance/dashboard",
            headers=maintenance_user_token_headers,
        )
        
        # This should succeed if the endpoint exists
        # If not implemented yet, this test will help define the requirement
        if response.status_code == 404:
            pytest.skip("Maintenance dashboard endpoint not yet implemented")
        else:
            assert response.status_code == 200
            dashboard_data = response.json()
            # Expected dashboard fields
            expected_fields = [
                "total_scheduled", "total_in_progress", "total_completed_this_month",
                "total_overdue", "urgent_maintenance", "average_completion_time"
            ]
            for field in expected_fields:
                assert field in dashboard_data

    def test_maintenance_statistics(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test maintenance statistics endpoint."""
        response = client.get(
            f"{settings.API_V1_STR}/road-maintenance/statistics",
            headers=maintenance_user_token_headers,
        )
        
        # This should succeed if the endpoint exists
        if response.status_code == 404:
            pytest.skip("Maintenance statistics endpoint not yet implemented")
        else:
            assert response.status_code == 200
            stats_data = response.json()
            # Expected statistics fields
            expected_fields = [
                "period_start", "period_end", "total_maintenance_jobs",
                "completed_jobs", "on_time_completion_rate"
            ]
            for field in expected_fields:
                assert field in stats_data 