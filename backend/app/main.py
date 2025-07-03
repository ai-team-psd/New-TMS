from contextlib import asynccontextmanager
import sentry_sdk
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.routing import APIRoute
from starlette.middleware.cors import CORSMiddleware

from app.api.main import api_router
from app.core.config import settings
from app.core.logger import app_logger
from app.tasks import (
    # monitor_all_roads_traffic,
    update_anpr_data_best_available, 
)


def custom_generate_unique_id(route: APIRoute) -> str:
    return f"{route.tags[0]}-{route.name}"

# Initialize the scheduler
scheduler = BackgroundScheduler()

# =============================================================================
# SCHEDULED TASKS CONFIGURATION
# =============================================================================

# 🚗 TRAFFIC MONITORING TASKS
# Monitor all roads using Google Routes API v2 - every 15 minutes (7 AM - 9 PM)
# scheduler.add_job(
#     monitor_all_roads_traffic, 
#     'cron', 
#     minute='0-59/30',  # Every 15 minutes 
#     hour='7-20',       # Only between 7:00 AM and 8:59 PM (covers until 9:00 PM)
#     max_instances=1,
#     id='monitor_all_roads_traffic',
#     name='Monitor All Roads Traffic (Google Routes API v2 - 7AM-9PM)'
# )

# 🔄 DATA SYNC TASKS
# Update ANPR data from external sources - every 60 seconds (optimized to prevent overlapping runs)

if settings.ANPR_DATA_COLLECTION:
    scheduler.add_job(
        update_anpr_data_best_available, 
        'interval', 
        seconds=30,  # Increased from 30s to 60s to prevent overlapping runs
        max_instances=1,  # Prevent overlapping runs
        id='update_anpr_data',
        name='Update ANPR Data from External Sources'
    )
else:
    app_logger.info("ANPR DATA COLLECTION is disabled")


if settings.SENTRY_DSN and settings.ENVIRONMENT != "local":
    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start scheduler on startup
    app_logger.info("🚀 Starting application scheduler")
    app_logger.info("📋 Scheduled Tasks:")
    app_logger.info("   • Traffic Monitoring (All Roads): Every 15 minutes (7 AM - 9 PM)")
    app_logger.info("   • ANPR Data Sync: Every 30 seconds from MSSQL to PostgreSQL")
    
    scheduler.start()
    
    # Log scheduler status
    jobs = scheduler.get_jobs()
    app_logger.info(f"✅ Scheduler started with {len(jobs)} active jobs")
    for job in jobs:
        app_logger.info(f"   • {job.name} (ID: {job.id})")
    
    yield
    
    # Shutdown scheduler on shutdown
    app_logger.info("🛑 Shutting down application scheduler")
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

app_logger.info(f"🎯 Application startup complete: {settings.PROJECT_NAME} in {settings.ENVIRONMENT} environment")
