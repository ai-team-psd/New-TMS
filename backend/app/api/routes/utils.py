from fastapi import APIRouter, Depends
from pydantic.networks import EmailStr
from pydantic import BaseModel
from typing import Dict, Any

from app.api.deps import get_current_active_superuser
from app.models.models import Message
from app.utils import generate_test_email, send_email
from app.core.mongo import check_mongo_connectivity, get_mongo_collections_info

router = APIRouter(prefix="/utils", tags=["utils"])


class HealthCheckResponse(BaseModel):
    """Health check response model."""
    status: str
    timestamp: str
    services: Dict[str, Any]


class DatabaseStatusResponse(BaseModel):
    """Database status response model."""
    postgresql: Dict[str, Any]
    mongodb: Dict[str, Any]


@router.post(
    "/test-email/",
    dependencies=[Depends(get_current_active_superuser)],
    status_code=201,
)
def test_email(email_to: EmailStr) -> Message:
    """
    Test emails.
    """
    email_data = generate_test_email(email_to=email_to)
    send_email(
        email_to=email_to,
        subject=email_data.subject,
        html_content=email_data.html_content,
    )
    return Message(message="Test email sent")


@router.get("/health-check/")
async def health_check() -> bool:
    """
    Simple health check for Docker/Docker Compose health checks.
    Returns True if the service is running.
    """
    return True


@router.get("/health-check/detailed", response_model=HealthCheckResponse)
async def detailed_health_check() -> HealthCheckResponse:
    """
    Detailed health check including database connectivity.
    """
    from datetime import datetime
    
    # Check MongoDB connectivity
    mongo_connected, mongo_message = check_mongo_connectivity()
    mongo_info = get_mongo_collections_info() if mongo_connected else {}
    
    services = {
        "api": {
            "status": "healthy",
            "message": "API service is running"
        },
        "mongodb": {
            "status": "healthy" if mongo_connected else "unhealthy",
            "message": mongo_message,
            "collections_info": mongo_info if mongo_connected else None
        }
    }
    
    overall_status = "healthy" if mongo_connected else "degraded"
    
    return HealthCheckResponse(
        status=overall_status,
        timestamp=datetime.now().isoformat(),
        services=services
    )


@router.get("/database-status", response_model=DatabaseStatusResponse)
async def database_status() -> DatabaseStatusResponse:
    """
    Check the status of all database connections.
    """
    from app.core.db import engine
    from sqlalchemy import text
    
    # Check PostgreSQL connectivity
    postgresql_status = {
        "status": "unknown",
        "message": "Not checked",
        "connection_pool_info": None
    }
    
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            if result.fetchone():
                postgresql_status = {
                    "status": "healthy",
                    "message": "PostgreSQL connection successful",
                    "connection_pool_info": {
                        "pool_size": engine.pool.size(),
                        "checked_in": engine.pool.checkedin(),
                        "checked_out": engine.pool.checkedout(),
                        "overflow": engine.pool.overflow(),
                        "invalid": engine.pool.invalid()
                    }
                }
    except Exception as e:
        postgresql_status = {
            "status": "unhealthy", 
            "message": f"PostgreSQL connection failed: {str(e)}",
            "connection_pool_info": None
        }
    
    # Check MongoDB connectivity
    mongo_connected, mongo_message = check_mongo_connectivity()
    mongo_info = get_mongo_collections_info()
    
    mongodb_status = {
        "status": "healthy" if mongo_connected else "unhealthy",
        "message": mongo_message,
        "collections_info": mongo_info
    }
    
    return DatabaseStatusResponse(
        postgresql=postgresql_status,
        mongodb=mongodb_status
    )
