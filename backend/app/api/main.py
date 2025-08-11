from fastapi import APIRouter

from app.api.routes import (
    ai_surveillance,
    anpr,
    anpr_aggregation,
    cameras,
    items,
    login,
    private,
    roads,
    road_status,
    users,
    utils,
    vehicles,
    history_roads,
    accidents,
    alert_rules,
    alerts,
)
from app.core.config import settings

api_router = APIRouter()
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(items.router)
api_router.include_router(anpr.router)
api_router.include_router(cameras.router)
api_router.include_router(vehicles.router)
api_router.include_router(roads.router)
api_router.include_router(road_status.router)
api_router.include_router(history_roads.router)
api_router.include_router(accidents.router)
api_router.include_router(ai_surveillance.router)

# ANPR Alert System Routes
api_router.include_router(alert_rules.router, prefix="/alert-rules", tags=["alert-rules"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])

# ANPR Aggregation Management Routes
api_router.include_router(anpr_aggregation.router, prefix="/anpr-aggregation", tags=["anpr-aggregation"])

if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
