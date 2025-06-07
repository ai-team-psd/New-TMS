from fastapi import APIRouter

from app.api.routes import (
    ai_surveillance,
    anpr,
    cameras,
    items,
    login,
    private,
    roads,
    traffic_monitoring,
    users,
    utils,
    vehicles,
    history_roads,
    accidents,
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
api_router.include_router(history_roads.router)
api_router.include_router(accidents.router)
api_router.include_router(ai_surveillance.router)
api_router.include_router(traffic_monitoring.router)
if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
