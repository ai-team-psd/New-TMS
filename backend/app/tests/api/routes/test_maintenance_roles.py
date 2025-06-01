"""
Tests for maintenance role functionality in the TMS system.

This module tests:
- User creation with maintenance role
- Authentication and authorization for maintenance users
- Access control for maintenance-specific endpoints
- Role-based permissions for road maintenance operations
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app import crud
from app.core.config import settings
from app.models.models import User, UserCreate, UserRole, RoadMaintenance, Roads
from app.tests.utils.utils import (
    random_email,
    random_lower_string,
    create_random_user,
    get_superuser_token_headers,
)


class TestMaintenanceRoleCreation:
    """Test creating users with maintenance role."""

    def test_create_user_with_maintenance_role(
        self, client: TestClient, superuser_token_headers: dict[str, str], db: Session
    ) -> None:
        """Test that a superuser can create a user with maintenance role."""
        email = random_email()
        password = random_lower_string()
        full_name = "Maintenance User"
        
        data = {
            "email": email,
            "password": password,
            "full_name": full_name,
            "role": UserRole.maintenance.value,
            "is_active": True,
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/users/",
            headers=superuser_token_headers,
            json=data,
        )
        
        assert response.status_code == 200
        created_user = response.json()
        assert created_user["email"] == email
        assert created_user["full_name"] == full_name
        assert created_user["role"] == UserRole.maintenance.value
        assert created_user["is_active"] is True
        assert created_user["is_superuser"] is False
        
        # Verify in database
        user_in_db = crud.get_user_by_email(session=db, email=email)
        assert user_in_db
        assert user_in_db.role == UserRole.maintenance

    def test_create_maintenance_user_by_non_superuser_fails(
        self, client: TestClient, normal_user_token_headers: dict[str, str]
    ) -> None:
        """Test that non-superuser cannot create maintenance users."""
        email = random_email()
        password = random_lower_string()
        
        data = {
            "email": email,
            "password": password,
            "role": UserRole.maintenance.value,
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/users/",
            headers=normal_user_token_headers,
            json=data,
        )
        
        assert response.status_code == 403
        assert response.json()["detail"] == "The user doesn't have enough privileges"

    def test_update_user_role_to_maintenance(
        self, client: TestClient, superuser_token_headers: dict[str, str], db: Session
    ) -> None:
        """Test updating an existing user's role to maintenance."""
        # Create a regular user first
        user = create_random_user(db)
        
        data = {"role": UserRole.maintenance.value}
        
        response = client.patch(
            f"{settings.API_V1_STR}/users/{user.id}",
            headers=superuser_token_headers,
            json=data,
        )
        
        assert response.status_code == 200
        updated_user = response.json()
        assert updated_user["role"] == UserRole.maintenance.value
        
        # Verify in database
        db.refresh(user)
        assert user.role == UserRole.maintenance


class TestMaintenanceRoleAuthentication:
    """Test authentication and token generation for maintenance users."""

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
    def maintenance_user_token_headers(
        self, client: TestClient, maintenance_user: User
    ) -> dict[str, str]:
        """Get authentication headers for maintenance user."""
        login_data = {
            "username": maintenance_user.email,
            "password": "password",  # Default password from create_random_user
        }
        
        # We need to set the password properly
        from app.core.security import get_password_hash
        maintenance_user.hashed_password = get_password_hash("password")
        
        response = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
        tokens = response.json()
        access_token = tokens["access_token"]
        return {"Authorization": f"Bearer {access_token}"}

    def test_maintenance_user_login(
        self, client: TestClient, maintenance_user: User
    ) -> None:
        """Test that maintenance user can login and get access token."""
        # Set password for the user
        from app.core.security import get_password_hash
        maintenance_user.hashed_password = get_password_hash("testpassword")
        
        login_data = {
            "username": maintenance_user.email,
            "password": "testpassword",
        }
        
        response = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
        
        assert response.status_code == 200
        tokens = response.json()
        assert "access_token" in tokens
        assert "token_type" in tokens
        assert tokens["token_type"] == "bearer"

    def test_maintenance_user_get_me(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that maintenance user can access their own profile."""
        response = client.get(
            f"{settings.API_V1_STR}/users/me",
            headers=maintenance_user_token_headers,
        )
        
        assert response.status_code == 200
        current_user = response.json()
        assert current_user["role"] == UserRole.maintenance.value
        assert current_user["is_active"] is True
        assert current_user["is_superuser"] is False


class TestMaintenanceRolePermissions:
    """Test permissions and access control for maintenance role."""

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
    def maintenance_user_token_headers(
        self, client: TestClient, maintenance_user: User
    ) -> dict[str, str]:
        """Get authentication headers for maintenance user."""
        from app.core.security import get_password_hash
        maintenance_user.hashed_password = get_password_hash("password")
        
        login_data = {
            "username": maintenance_user.email,
            "password": "password",
        }
        
        response = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
        tokens = response.json()
        access_token = tokens["access_token"]
        return {"Authorization": f"Bearer {access_token}"}

    def test_maintenance_user_cannot_create_other_users(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that maintenance users cannot create other users."""
        email = random_email()
        password = random_lower_string()
        
        data = {
            "email": email,
            "password": password,
            "role": UserRole.user.value,
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/users/",
            headers=maintenance_user_token_headers,
            json=data,
        )
        
        assert response.status_code == 403

    def test_maintenance_user_cannot_delete_users(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str], 
        road_user: User
    ) -> None:
        """Test that maintenance users cannot delete other users."""
        response = client.delete(
            f"{settings.API_V1_STR}/users/{road_user.id}",
            headers=maintenance_user_token_headers,
        )
        
        assert response.status_code == 403

    def test_maintenance_user_cannot_list_all_users(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that maintenance users cannot list all users."""
        response = client.get(
            f"{settings.API_V1_STR}/users/",
            headers=maintenance_user_token_headers,
        )
        
        assert response.status_code == 403

    def test_maintenance_user_can_update_own_profile(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that maintenance users can update their own profile."""
        new_full_name = "Updated Maintenance User"
        
        data = {"full_name": new_full_name}
        
        response = client.patch(
            f"{settings.API_V1_STR}/users/me",
            headers=maintenance_user_token_headers,
            json=data,
        )
        
        assert response.status_code == 200
        updated_user = response.json()
        assert updated_user["full_name"] == new_full_name

    def test_maintenance_user_cannot_change_own_role(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that maintenance users cannot change their own role."""
        data = {"role": UserRole.admin.value}
        
        response = client.patch(
            f"{settings.API_V1_STR}/users/me",
            headers=maintenance_user_token_headers,
            json=data,
        )
        
        # The role should remain unchanged
        response = client.get(
            f"{settings.API_V1_STR}/users/me",
            headers=maintenance_user_token_headers,
        )
        
        current_user = response.json()
        assert current_user["role"] == UserRole.maintenance.value


class TestMaintenanceRoleInRoadOperations:
    """Test maintenance role permissions in road-related operations."""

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
    def maintenance_user_token_headers(
        self, client: TestClient, maintenance_user: User
    ) -> dict[str, str]:
        """Get authentication headers for maintenance user."""
        from app.core.security import get_password_hash
        maintenance_user.hashed_password = get_password_hash("password")
        
        login_data = {
            "username": maintenance_user.email,
            "password": "password",
        }
        
        response = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
        tokens = response.json()
        access_token = tokens["access_token"]
        return {"Authorization": f"Bearer {access_token}"}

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

    def test_maintenance_user_can_access_roads(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that maintenance users can access roads endpoints."""
        response = client.get(
            f"{settings.API_V1_STR}/roads/",
            headers=maintenance_user_token_headers,
        )
        
        # This should succeed based on the roads.py route permissions
        assert response.status_code == 200

    def test_maintenance_user_can_create_road(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str]
    ) -> None:
        """Test that maintenance users can create roads."""
        road_data = {
            "road_name": "Maintenance Test Road",
            "start_location": "Point A",
            "end_location": "Point B",
            "distance": "25 km",
            "duration": "30 min",
            "duration_in_traffic": "40 min",
            "polyline": "test_polyline",
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/roads/",
            headers=maintenance_user_token_headers,
            json=road_data,
        )
        
        # This should succeed based on the roads.py route permissions
        assert response.status_code == 200
        created_road = response.json()
        assert created_road["road_name"] == road_data["road_name"]

    def test_maintenance_user_can_update_road(
        self, client: TestClient, maintenance_user_token_headers: dict[str, str],
        sample_road: Roads
    ) -> None:
        """Test that maintenance users can update roads."""
        update_data = {
            "road_name": "Updated Test Highway",
            "distance": "55 km",
        }
        
        response = client.patch(
            f"{settings.API_V1_STR}/roads/{sample_road.id}",
            headers=maintenance_user_token_headers,
            json=update_data,
        )
        
        # This should succeed based on the roads.py route permissions
        assert response.status_code == 200
        updated_road = response.json()
        assert updated_road["road_name"] == update_data["road_name"]

    def test_regular_user_cannot_access_roads(
        self, client: TestClient, normal_user_token_headers: dict[str, str]
    ) -> None:
        """Test that regular users cannot access roads endpoints."""
        response = client.get(
            f"{settings.API_V1_STR}/roads/",
            headers=normal_user_token_headers,
        )
        
        # This should fail based on the roads.py route permissions
        assert response.status_code == 403


class TestMaintenanceRoleValidation:
    """Test validation and edge cases for maintenance role."""

    def test_invalid_role_assignment(
        self, client: TestClient, superuser_token_headers: dict[str, str]
    ) -> None:
        """Test that invalid roles are rejected."""
        email = random_email()
        password = random_lower_string()
        
        data = {
            "email": email,
            "password": password,
            "role": "invalid_role",
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/users/",
            headers=superuser_token_headers,
            json=data,
        )
        
        assert response.status_code == 422  # Validation error

    def test_create_maintenance_user_with_missing_fields(
        self, client: TestClient, superuser_token_headers: dict[str, str]
    ) -> None:
        """Test creating maintenance user with missing required fields."""
        data = {
            "role": UserRole.maintenance.value,
            # Missing email and password
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/users/",
            headers=superuser_token_headers,
            json=data,
        )
        
        assert response.status_code == 422  # Validation error

    def test_maintenance_role_enum_values(self, db: Session) -> None:
        """Test that maintenance role enum is properly defined."""
        # Test direct enum usage
        assert UserRole.maintenance in UserRole
        assert UserRole.maintenance.value == "maintenance"
        
        # Test creating user with enum directly
        user_in = UserCreate(
            email=random_email(),
            password=random_lower_string(),
            role=UserRole.maintenance,
        )
        user = crud.create_user(session=db, user_create=user_in)
        assert user.role == UserRole.maintenance

    def test_all_user_roles_available(self) -> None:
        """Test that all expected user roles are available."""
        expected_roles = {
            "admin", "user", "accident", "camera", "road", 
            "vehicle", "ai_surveillance", "maintenance"
        }
        
        actual_roles = {role.value for role in UserRole}
        assert expected_roles == actual_roles

    def test_maintenance_role_string_representation(self) -> None:
        """Test string representation of maintenance role."""
        role = UserRole.maintenance
        assert str(role) == "maintenance"
        assert role.value == "maintenance"


# Integration tests for maintenance workflow
class TestMaintenanceWorkflow:
    """Integration tests for complete maintenance user workflow."""

    @pytest.fixture
    def maintenance_user_setup(
        self, client: TestClient, superuser_token_headers: dict[str, str], db: Session
    ) -> tuple[User, dict[str, str]]:
        """Set up a complete maintenance user with authentication."""
        # Create maintenance user
        email = random_email()
        password = "maintenance_password"
        
        data = {
            "email": email,
            "password": password,
            "full_name": "Maintenance Worker",
            "role": UserRole.maintenance.value,
            "is_active": True,
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/users/",
            headers=superuser_token_headers,
            json=data,
        )
        
        assert response.status_code == 200
        user_data = response.json()
        
        # Get user from database
        user = crud.get_user_by_email(session=db, email=email)
        
        # Login and get token
        login_data = {"username": email, "password": password}
        response = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
        tokens = response.json()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        
        return user, headers

    def test_complete_maintenance_user_workflow(
        self, client: TestClient, maintenance_user_setup: tuple[User, dict[str, str]]
    ) -> None:
        """Test complete workflow from user creation to road operations."""
        user, headers = maintenance_user_setup
        
        # 1. Verify user can access their profile
        response = client.get(f"{settings.API_V1_STR}/users/me", headers=headers)
        assert response.status_code == 200
        profile = response.json()
        assert profile["role"] == UserRole.maintenance.value
        
        # 2. Verify user can access roads
        response = client.get(f"{settings.API_V1_STR}/roads/", headers=headers)
        assert response.status_code == 200
        
        # 3. Verify user can create a road
        road_data = {
            "road_name": "Workflow Test Road",
            "start_location": "Start Point",
            "end_location": "End Point",
            "distance": "10 km",
            "duration": "15 min",
            "duration_in_traffic": "20 min",
            "polyline": "workflow_polyline",
        }
        
        response = client.post(
            f"{settings.API_V1_STR}/roads/",
            headers=headers,
            json=road_data,
        )
        assert response.status_code == 200
        created_road = response.json()
        
        # 4. Verify user can update the created road
        update_data = {"road_name": "Updated Workflow Road"}
        response = client.patch(
            f"{settings.API_V1_STR}/roads/{created_road['id']}",
            headers=headers,
            json=update_data,
        )
        assert response.status_code == 200
        
        # 5. Verify user cannot perform admin actions
        response = client.get(f"{settings.API_V1_STR}/users/", headers=headers)
        assert response.status_code == 403 