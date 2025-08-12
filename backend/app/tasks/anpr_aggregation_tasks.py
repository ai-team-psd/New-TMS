"""
ANPR Data Aggregation Tasks

This module contains background task functions for APScheduler integration.
These tasks handle the scheduled aggregation of ANPR data into time-based summaries
with enhanced error handling and parameter limit protection.
"""

from datetime import datetime
import asyncio
import logging
import psycopg

from app.services.anpr_aggregation_service import anpr_aggregation_service
from app.core.logger import app_logger

# Configure logging
logger = logging.getLogger(__name__)

def run_minutely_aggregation():
    """
    Background task for minutely ANPR data aggregation.
    Runs every minute to aggregate the previous completed minute.
    Enhanced with parameter limit protection and emergency handling.
    
    This task is scheduled by APScheduler and runs in sync context,
    so we need to use asyncio.run() to execute the async service method.
    """
    try:
        app_logger.info("🔄 Starting minutely ANPR aggregation...")
        
        # Use the safe aggregation method with parameter limit protection
        result = asyncio.run(anpr_aggregation_service.aggregate_minutely_data_safe())
        
        if result["status"] == "success":
            batch_indicator = " (batch mode)" if result.get("batch_mode") else ""
            app_logger.info(
                f"✅ Minutely aggregation successful{batch_indicator}: "
                f"{result['cameras_processed']} cameras, "
                f"{result['total_detections']} total detections for {result['minute']}"
            )
        elif result["status"] == "parameter_limit_error":
            app_logger.error(f"❌ Parameter limit exceeded in minutely aggregation: {result.get('error')}")
            app_logger.critical("🚨 ANPR system requires emergency batch processing")
            
            # Trigger emergency batch processing
            emergency_result = asyncio.run(anpr_aggregation_service.emergency_batch_processing())
            
            if emergency_result["status"] == "emergency_completed":
                app_logger.info(f"✅ Emergency processing completed: {emergency_result['processed_minutes']} minutes")
            else:
                app_logger.critical(f"🚨 Emergency processing failed: {emergency_result.get('error')}")
                # Alert operations team for critical TMS failure
                app_logger.critical("🚨 ANPR system requires immediate manual intervention - traffic monitoring compromised")
                
        elif result["status"] == "skipped":
            app_logger.debug(f"ℹ️ Minutely aggregation {result['status']}: {result.get('reason', '')}")
        else:
            app_logger.warning(f"⚠️ Minutely aggregation returned unexpected status: {result['status']}")
            
    except psycopg.OperationalError as e:
        error_msg = str(e)
        if "number of parameters must be between 0 and 65535" in error_msg:
            app_logger.error("❌ PostgreSQL parameter limit exceeded in minutely aggregation")
            app_logger.critical("🚨 Triggering emergency batch processing for parameter limit issue")
            
            try:
                emergency_result = asyncio.run(anpr_aggregation_service.emergency_batch_processing())
                app_logger.info(f"✅ Emergency batch processing result: {emergency_result['status']}")
            except Exception as emergency_error:
                app_logger.critical(f"🚨 Emergency processing also failed: {str(emergency_error)}")
        else:
            app_logger.error(f"❌ PostgreSQL error in minutely aggregation: {error_msg}", exc_info=True)
    except Exception as e:
        app_logger.error(f"❌ Minutely ANPR aggregation failed: {str(e)}", exc_info=True)


def run_hourly_aggregation():
    """
    Background task for hourly ANPR data aggregation.
    Runs at the start of each hour to aggregate the previous completed hour.
    Enhanced with parameter limit protection.
    
    This task is scheduled by APScheduler and runs in sync context,
    so we need to use asyncio.run() to execute the async service method.
    """
    try:
        app_logger.info("🔄 Starting hourly ANPR aggregation...")
        
        result = asyncio.run(anpr_aggregation_service.aggregate_hourly_data())
        
        if result["status"] == "success":
            app_logger.info(
                f"✅ Hourly aggregation successful: "
                f"{result['cameras_processed']} cameras, "
                f"{result['total_detections']} total detections for {result['hour']}"
            )
        elif result["status"] == "skipped":
            app_logger.debug(f"ℹ️ Hourly aggregation {result['status']}: {result.get('reason', '')}")
        else:
            app_logger.warning(f"⚠️ Hourly aggregation returned unexpected status: {result['status']}")
            
    except psycopg.OperationalError as e:
        error_msg = str(e)
        if "number of parameters must be between 0 and 65535" in error_msg:
            app_logger.error("❌ PostgreSQL parameter limit exceeded in hourly aggregation")
            app_logger.critical("🚨 Hourly aggregation requires manual attention - consider data archiving")
        else:
            app_logger.error(f"❌ PostgreSQL error in hourly aggregation: {error_msg}", exc_info=True)
    except Exception as e:
        app_logger.error(f"❌ Hourly ANPR aggregation failed: {str(e)}", exc_info=True)


def run_daily_aggregation():
    """
    Background task for daily ANPR data aggregation.
    Runs at midnight to aggregate the previous completed day.
    Enhanced with parameter limit protection.
    
    This task is scheduled by APScheduler and runs in sync context,
    so we need to use asyncio.run() to execute the async service method.
    """
    try:
        app_logger.info("🔄 Starting daily ANPR aggregation...")
        
        result = asyncio.run(anpr_aggregation_service.aggregate_daily_data())
        
        if result["status"] == "success":
            app_logger.info(
                f"✅ Daily aggregation successful: "
                f"{result['cameras_processed']} cameras, "
                f"{result['total_detections']} total detections for {result['date'].date()}"
            )
        elif result["status"] == "skipped":
            app_logger.debug(f"ℹ️ Daily aggregation {result['status']}: {result.get('reason', '')}")
        else:
            app_logger.warning(f"⚠️ Daily aggregation returned unexpected status: {result['status']}")
            
    except psycopg.OperationalError as e:
        error_msg = str(e)
        if "number of parameters must be between 0 and 65535" in error_msg:
            app_logger.error("❌ PostgreSQL parameter limit exceeded in daily aggregation")
            app_logger.critical("🚨 Daily aggregation requires immediate attention - database optimization needed")
        else:
            app_logger.error(f"❌ PostgreSQL error in daily aggregation: {error_msg}", exc_info=True)
    except Exception as e:
        app_logger.error(f"❌ Daily ANPR aggregation failed: {str(e)}", exc_info=True)


def check_aggregation_health():
    """
    Health check task for ANPR aggregation system.
    Runs periodically to monitor system health and log statistics.
    
    This provides operational visibility into the aggregation system
    and helps detect issues early.
    """
    try:
        app_logger.info("🩺 Checking ANPR aggregation health...")
        
        result = asyncio.run(anpr_aggregation_service.get_aggregation_health())
        
        app_logger.info(
            f"📊 ANPR Aggregation Health Report: "
            f"Minutely(10min): {result['minutely_records_last_10min']}, "
            f"Hourly(24h): {result['hourly_records_last_24h']}, "
            f"Daily(7d): {result['daily_records_last_7days']}"
        )
        
        # Alert if no recent activity detected
        if result['minutely_records_last_10min'] == 0:
            app_logger.warning("⚠️ No minutely aggregations found in last 10 minutes")
        
        if result['hourly_records_last_24h'] == 0:
            app_logger.warning("⚠️ No hourly aggregations found in last 24 hours")
            
        if result['daily_records_last_7days'] == 0:
            app_logger.warning("⚠️ No daily aggregations found in last 7 days")
        
    except Exception as e:
        app_logger.error(f"❌ ANPR aggregation health check failed: {str(e)}", exc_info=True)


def manual_backfill_task(start_date: datetime, end_date: datetime, period_type: str = "daily"):
    """
    Manual backfill task for ANPR data aggregation.
    This is not scheduled automatically but can be triggered manually for data recovery.
    
    Args:
        start_date: Start date for backfill
        end_date: End date for backfill  
        period_type: Type of aggregation ("minutely", "hourly", "daily")
        
    Warning: This can be resource intensive for large date ranges.
    """
    try:
        app_logger.info(f"🔄 Starting manual ANPR backfill: {period_type} from {start_date} to {end_date}")
        
        result = asyncio.run(
            anpr_aggregation_service.backfill_aggregations(start_date, end_date, period_type)
        )
        
        if result["status"] == "success":
            app_logger.info(
                f"✅ Backfill completed successfully: "
                f"{result['processed_periods']} periods, "
                f"{result['total_cameras']} cameras, "
                f"{result['total_detections']} detections, "
                f"{len(result['errors'])} errors"
            )
            
            if result['errors']:
                app_logger.warning(f"⚠️ Backfill completed with {len(result['errors'])} errors:")
                for error in result['errors'][:5]:  # Show first 5 errors
                    app_logger.warning(f"   - {error}")
                    
        else:
            app_logger.error(f"❌ Backfill failed: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        app_logger.error(f"❌ Manual ANPR backfill failed: {str(e)}", exc_info=True)
