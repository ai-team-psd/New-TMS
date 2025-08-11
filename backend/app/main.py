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
    process_new_anpr_detections_sync,
    cleanup_old_alerts,
    generate_alert_statistics,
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
# Update ANPR data from external sources - every 30 seconds (optimized to prevent overlapping runs)
if settings.ANPR_DATA_COLLECTION:
    scheduler.add_job(
        update_anpr_data_best_available, 
        'interval', 
        seconds=30,  # Every 30 seconds for data collection (allows time for large datasets)
        max_instances=1,  # Prevent overlapping runs
        id='update_anpr_data',
        name='Update ANPR Data from External Sources'
    )
else:
    app_logger.info("ANPR DATA COLLECTION is disabled")

# 🚨 ANPR ALERT PROCESSING TASKS
# Process new ANPR detections for alert generation - every 60 seconds (after data collection)
scheduler.add_job(
    process_new_anpr_detections_sync,
    'interval',
    seconds=60,  # Every 60 seconds to allow data collection to complete first
    max_instances=1,  # Prevent overlapping runs
    id='process_anpr_alerts',
    name='Process ANPR Detections for Alert Generation'
)

# Clean up old alerts - daily at 2:00 AM
scheduler.add_job(
    cleanup_old_alerts,
    'cron',
    hour=2,  # 2:00 AM
    minute=0,
    max_instances=1,
    id='cleanup_old_alerts',
    name='Cleanup Old Alerts and Archive Data'
)

# Generate alert statistics - every hour during business hours (7 AM - 9 PM)
scheduler.add_job(
    generate_alert_statistics,
    'cron',
    minute=0,  # At the top of every hour
    hour='7-21',  # 7:00 AM to 9:00 PM
    max_instances=1,
    id='generate_alert_statistics',
    name='Generate Alert Statistics for Dashboard'
)


if settings.SENTRY_DSN and settings.ENVIRONMENT != "local":
    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start scheduler on startup
    app_logger.info("🚀 Starting application scheduler")
    app_logger.info("📋 Scheduled Tasks:")
    app_logger.info("   • Traffic Monitoring (All Roads): Every 15 minutes (7 AM - 9 PM) [DISABLED]")
    app_logger.info("   • ANPR Data Sync: Every 5 minutes from MSSQL to PostgreSQL")
    app_logger.info("   • ANPR Alert Processing: Every 60 seconds for real-time alerts")
    app_logger.info("   • Alert Cleanup: Daily at 2:00 AM for data maintenance")
    app_logger.info("   • Alert Statistics: Every hour (7 AM - 9 PM) for dashboard")
    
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
