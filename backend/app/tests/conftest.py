from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, delete, create_engine, SQLModel
from sqlmodel.pool import StaticPool
from datetime import datetime, timedelta
import pytest_asyncio

from app.core.config import settings
from app.core.db import engine, init_db
from app.api.deps import get_db
from app.main import app
from app.models.models import Item, User, UserCreate, Vehicles, ANPRData, AlertRule, ANPRAlert, AlertRuleCreate
from app.tests.utils.user import authentication_token_from_email
from app.tests.utils.utils import get_superuser_token_headers
from app.core.security import get_password_hash


# ANPR Task Testing Fixtures
@pytest.fixture
def anpr_test_data():
    """
    Provide consistent test data for ANPR tests.
    """
    return {
        "small_dataset": [
            (2147483649, "ABC123", "2024-06-24", "10:30:00", 1),
            (2147483650, "XYZ789", "2024-06-24", "10:31:00", 2),
            (2147483651, "DEF456", "2024-06-24", "10:32:00", 1),
        ],
        "large_dataset_size": 2500,
        "batch_sizes": [500, 1000, 2000],
        "null_values": [
            (2147483660, None, "2024-06-24", "10:30:00", None),
            (2147483661, "VALID", None, "10:31:00", 1),
            (2147483662, "VALID2", "2024-06-24", None, 2),
        ],
        "large_read_ids": [
            9223372036854775800,
            9223372036854775801,
            9223372036854775802,
        ]
    }


@pytest.fixture(scope="session", autouse=True)
def db() -> Generator[Session, None, None]:
    with Session(engine) as session:
        init_db(session)
        yield session
        # Clean up in correct order to avoid foreign key violations
        from app.models.models import ANPRAlert, AlertRule
        
        # Delete alerts first (they reference alert rules and users)
        statement = delete(ANPRAlert)
        session.execute(statement)
        
        # Delete alert rules (they reference users)
        statement = delete(AlertRule)
        session.execute(statement)
        
        # Now safe to delete items and users
        statement = delete(Item)
        session.execute(statement)
        statement = delete(User)
        session.execute(statement)
        session.commit()


@pytest.fixture(scope="module")
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    return get_superuser_token_headers(client)


@pytest.fixture(scope="module")
def normal_user_token_headers(client: TestClient, db: Session) -> dict[str, str]:
    return authentication_token_from_email(
        client=client, email=settings.EMAIL_TEST_USER, db=db
    )


# Test database setup
@pytest.fixture(name="session")
def session_fixture():
    """Create test database session."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session):
    """Create test client with database session override."""
    def get_session_override():
        return session

    app.dependency_overrides[get_db] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


# User fixtures
@pytest.fixture(name="test_user")
def test_user_fixture(session: Session):
    """Create test user."""
    user = User(
        email="test@example.com",
        full_name="Test User",
        hashed_password=get_password_hash("testpassword"),
        is_active=True,
        is_superuser=False
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture(name="test_superuser")
def test_superuser_fixture(session: Session):
    """Create test superuser."""
    user = User(
        email="admin@example.com",
        full_name="Admin User",
        hashed_password=get_password_hash("adminpassword"),
        is_active=True,
        is_superuser=True
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


# Authentication fixtures
@pytest.fixture(name="user_token")
def user_token_fixture(client: TestClient, test_user: User):
    """Get authentication token for test user."""
    response = client.post(
        "/api/v1/login/access-token",
        data={"username": test_user.email, "password": "testpassword"}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(name="superuser_token")
def superuser_token_fixture(client: TestClient, test_superuser: User):
    """Get authentication token for test superuser."""
    response = client.post(
        "/api/v1/login/access-token",
        data={"username": test_superuser.email, "password": "adminpassword"}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# Vehicle and ANPR data fixtures
@pytest.fixture(name="test_vehicle")
def test_vehicle_fixture(session: Session):
    """Create test vehicle with concatenated plate number format."""
    vehicle = Vehicles(
        plat_num_extid="39",
        plat_num="22814",
        veh_need=True,  # Wanted vehicle
        veh_class="سيارة",
        color="أبيض",
        brand="تويوتا",
        model="كامري"
    )
    session.add(vehicle)
    session.commit()
    session.refresh(vehicle)
    return vehicle


@pytest.fixture(name="test_anpr_data")
def test_anpr_data_fixture(session: Session, test_vehicle: Vehicles):
    """Create test ANPR detection data."""
    anpr_data = ANPRData(
        plate_number="39-22814",  # Matches test_vehicle concatenated format
        cam_number=1,
        detection_timestamp=datetime.utcnow(),
        confidence=0.95,
        vehicle_metadata={"color": "white", "type": "sedan"}
    )
    session.add(anpr_data)
    session.commit()
    session.refresh(anpr_data)
    return anpr_data


# Alert rule fixtures
@pytest.fixture(name="test_alert_rule")
def test_alert_rule_fixture(session: Session, test_superuser: User):
    """Create test alert rule."""
    alert_rule = AlertRule(
        rule_name="مركبات مطلوبة",
        description="تنبيه عند رصد مركبة مطلوبة",
        is_active=True,
        alert_priority="critical",
        vehicle_classes=["سيارة", "شاحنة"],
        check_veh_need=True,
        alert_message_template="تم رصد مركبة مطلوبة: {plate_number}",
        notification_channels=["dashboard", "email"],
        created_by=test_superuser.id
    )
    session.add(alert_rule)
    session.commit()
    session.refresh(alert_rule)
    return alert_rule


@pytest.fixture(name="test_alert")
def test_alert_fixture(session: Session, test_vehicle: Vehicles, test_anpr_data: ANPRData, test_alert_rule: AlertRule):
    """Create test alert."""
    alert = ANPRAlert(
        alert_type="veh_need",
        alert_priority="critical",
        alert_message=f"تم رصد مركبة مطلوبة: {test_vehicle.plat_num_extid}-{test_vehicle.plat_num}",
        detection_timestamp=test_anpr_data.detection_timestamp,
        camera_number=test_anpr_data.cam_number,
        plate_number=test_anpr_data.plate_number,
        vehicle_metadata=test_anpr_data.vehicle_metadata,
        is_acknowledged=False,
        anpr_data_id=test_anpr_data.id,
        vehicle_id=test_vehicle.id,
        alert_rule_id=test_alert_rule.id
    )
    session.add(alert)
    session.commit()
    session.refresh(alert)
    return alert


# Multiple test data fixtures
@pytest.fixture(name="multiple_vehicles")
def multiple_vehicles_fixture(session: Session):
    """Create multiple test vehicles for testing."""
    vehicles = [
        Vehicles(
            plat_num_extid=39,
            plat_num=12345,
            veh_need=True,
            veh_class="سيارة",
            eng_capcity=1600,  # Required field
            fuel_type="بنزين",  # Required field 
            veh_city="الرياض"   # Required field
        ),
        Vehicles(
            plat_num_extid=40,
            plat_num=67890,
            veh_need=False,
            veh_class="شاحنة",
            eng_capcity=2400,  # Required field
            fuel_type="ديزل",   # Required field
            veh_city="جدة"     # Required field
        ),
        Vehicles(
            plat_num_extid=41,
            plat_num=11111,
            veh_need=True,
            veh_class="حافلة",
            eng_capcity=3000,  # Required field
            fuel_type="ديزل",   # Required field 
            veh_city="الدمام"   # Required field
        )
    ]

    for vehicle in vehicles:
        session.add(vehicle)

    session.commit()
    
    # Refresh vehicles to get their IDs
    for vehicle in vehicles:
        session.refresh(vehicle)
    
    return vehicles


@pytest.fixture(name="multiple_alerts")
def multiple_alerts_fixture(session: Session, test_alert_rule: AlertRule, multiple_vehicles: list[Vehicles]):
    """Create multiple test alerts with different priorities."""
    base_time = datetime.now()  # Use timezone-aware datetime

    alerts = []
    priorities = ["critical", "high", "medium", "low"]

    for i, vehicle in enumerate(multiple_vehicles):
        # Create ANPR data for each vehicle
        anpr_data = ANPRData(
            plate_number=f"{vehicle.plat_num_extid}-{vehicle.plat_num}",
            cam_number=i + 1,
            read_id=12345 + i  # Add read_id as it's required
        )
        session.add(anpr_data)
        session.flush()

        # Create alert
        alert = ANPRAlert(
            alert_type="veh_need" if vehicle.veh_need else "veh_class",
            alert_priority=priorities[i % len(priorities)],
            alert_message=f"Alert for vehicle {vehicle.plat_num_extid}-{vehicle.plat_num}",
            detection_timestamp=base_time - timedelta(hours=i),  # ANPRAlert has this field
            camera_number=anpr_data.cam_number,
            plate_number=anpr_data.plate_number,
            vehicle_metadata={},
            is_acknowledged=i % 2 == 0,  # Alternate acknowledged status
            anpr_data_id=anpr_data.id,
            vehicle_id=vehicle.id,
            alert_rule_id=test_alert_rule.id
        )
        session.add(alert)
        alerts.append(alert)

    session.commit()
    
    # Refresh alerts to get their IDs
    for alert in alerts:
        session.refresh(alert)
    
    return alerts


# Async test fixtures for real-time testing
@pytest_asyncio.fixture
async def async_session():
    """Create async database session for real-time tests."""
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
