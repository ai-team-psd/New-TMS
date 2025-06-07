from contextlib import asynccontextmanager
from datetime import timedelta

import sentry_sdk
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.routing import APIRoute
from starlette.middleware.cors import CORSMiddleware

from app.api.main import api_router
from app.core.config import settings
from app.core.logger import app_logger
from app.tasks import _count_and_store, monitor_amman_traffic, update_anpr_data, update_road_data


def custom_generate_unique_id(route: APIRoute) -> str:
    return f"{route.tags[0]}-{route.name}"

# Initialize the scheduler
scheduler = BackgroundScheduler()
# Define jobs for each interval
# scheduler.add_job(lambda: _count_and_store(timedelta(minutes=1), "minute"), 'interval', minutes=1, max_instances=3)
# scheduler.add_job(lambda: _count_and_store(timedelta(hours=1), "hour"), 'interval', hours=1, max_instances=3)
# scheduler.add_job(lambda: _count_and_store(timedelta(days=1), "day"), 'cron', hour=0, minute=0)

# Add road update scheduler - runs every 10 minutes between 8:00 AM and 8:00 PM
# scheduler.add_job(update_road_data, 'cron', minute='0-59/5', hour='8-19', max_instances=3)

# Add traffic monitoring scheduler - runs every 10 minutes between 7:00 AM and 9:00 PM
scheduler.add_job(monitor_amman_traffic, 'cron', minute='0-59/10', hour='7-21', max_instances=1)

# scheduler.add_job(update_anpr_data, 'interval', seconds=20, max_instances=3)

if settings.SENTRY_DSN and settings.ENVIRONMENT != "local":
    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start scheduler on startup
    app_logger.info("Starting application scheduler")
    scheduler.start()
    yield
    # Shutdown scheduler on shutdown
    app_logger.info("Shutting down application scheduler")
    scheduler.shutdown()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
    lifespan=lifespan,
)

# Set all CORS enabled origins
if settings.all_cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.all_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(api_router, prefix=settings.API_V1_STR)

app_logger.info(f"Application startup complete: {settings.PROJECT_NAME} in {settings.ENVIRONMENT} environment")
