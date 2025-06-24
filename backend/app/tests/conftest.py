from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, delete

from app.core.config import settings
from app.core.db import engine, init_db
from app.main import app
from app.models.models import Item, User
from app.tests.utils.user import authentication_token_from_email
from app.tests.utils.utils import get_superuser_token_headers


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
