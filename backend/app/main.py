from contextlib import asynccontextmanager
import sentry_sdk
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.routing import APIRoute
from starlette.middleware.cors import CORSMiddleware

from app.api.main import api_router
from app.core.config import settings
from app.core.logger import app_logger
from app.tasks_module import (
    # monitor_all_roads_traffic,
    update_anpr_data_best_available,
    process_new_anpr_detections_sync,
    cleanup_old_alerts,
    generate_alert_statistics,
)
from app.tasks.anpr_aggregation_tasks import (
    run_minutely_aggregation,
    run_hourly_aggregation, 
    run_daily_aggregation,
    check_aggregation_health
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
# scheduler.add_job(
#     process_new_anpr_detections_sync,
#     'interval',
#     seconds=60,  # Every 60 seconds to allow data collection to complete first
#     max_instances=1,  # Prevent overlapping runs
#     id='process_anpr_alerts',
#     name='Process ANPR Detections for Alert Generation'
# )

# Clean up old alerts - daily at 2:00 AM
# scheduler.add_job(
#     cleanup_old_alerts,
#     'cron',
#     hour=2,  # 2:00 AM
#     minute=0,
#     max_instances=1,
#     id='cleanup_old_alerts',
#     name='Cleanup Old Alerts and Archive Data'
# )

# Generate alert statistics - every hour during business hours (7 AM - 9 PM)
# scheduler.add_job(
#     generate_alert_statistics,
#     'cron',
#     minute=0,  # At the top of every hour
#     hour='7-21',  # 7:00 AM to 9:00 PM
#     max_instances=1,
#     id='generate_alert_statistics',
#     name='Generate Alert Statistics for Dashboard'
# )

# =============================================================================
# 📊 ANPR DATA AGGREGATION TASKS
# =============================================================================

# Minutely ANPR aggregation - every minute at 30 seconds past
scheduler.add_job(
    run_minutely_aggregation,
    'cron',
    second=30,  # Run at 30 seconds past each minute
    max_instances=1,
    id='anpr_minutely_aggregation',
    name='ANPR Minutely Data Aggregation'
)

# Hourly ANPR aggregation - at the start of each hour
scheduler.add_job(
    run_hourly_aggregation,
    'cron',
    minute=0,   # Run at minute 0 of each hour
    second=0,   # At 0 seconds
    max_instances=1,
    id='anpr_hourly_aggregation', 
    name='ANPR Hourly Data Aggregation'
)

# Daily ANPR aggregation - at midnight (00:01 AM)
scheduler.add_job(
    run_daily_aggregation,
    'cron',
    hour=0,     # Run at hour 0 (midnight)
    minute=1,   # At minute 1 (00:01 AM)
    second=0,   # At 0 seconds
    max_instances=1,
    id='anpr_daily_aggregation',
    name='ANPR Daily Data Aggregation'
)

# Health check - every 15 minutes
scheduler.add_job(
    check_aggregation_health,
    'cron',
    minute='*/15',  # Every 15 minutes
    max_instances=1,
    id='anpr_aggregation_health_check',
    name='ANPR Aggregation System Health Check'
)


if settings.SENTRY_DSN and settings.ENVIRONMENT != "local":
    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start scheduler on startup
    app_logger.info("🚀 Starting application scheduler")
    app_logger.info("📋 Scheduled Tasks:")
    app_logger.info("   • Traffic Monitoring (All Roads): Every 15 minutes (7 AM - 9 PM) [DISABLED]")
    app_logger.info("   • ANPR Data Sync: Every 30 seconds from MSSQL to PostgreSQL")
    app_logger.info("   • ANPR Alert Processing: Every 60 seconds for real-time alerts")
    app_logger.info("   • Alert Cleanup: Daily at 2:00 AM for data maintenance")
    app_logger.info("   • Alert Statistics: Every hour (7 AM - 9 PM) for dashboard")
    app_logger.info("   • ANPR Minutely Aggregation: Every minute at 30 seconds past")
    app_logger.info("   • ANPR Hourly Aggregation: Every hour at minute 0")
    app_logger.info("   • ANPR Daily Aggregation: Daily at 00:01 AM")
    app_logger.info("   • ANPR Health Check: Every 15 minutes for system monitoring")
    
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
