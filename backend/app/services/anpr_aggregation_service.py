"""
ANPR Data Aggregation Service

This module handles the aggregation of ANPR data into time-based summaries.
It provides functionality for minutely, hourly, and daily aggregations following
FastAPI + SQLModel + APScheduler patterns.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlmodel import Session, select, func
from sqlalchemy import text
import logging
from contextlib import contextmanager

from app.core.db import engine
from app.models.models import ANPRData, ANPRMinutely, ANPRHourly, ANPRDaily
from app.core.logger import app_logger

class ANPRAggregationService:
    """
    Service class for aggregating ANPR data into time-based summaries.
    
    Handles minutely, hourly, and daily aggregations following the patterns:
    - Session management via dependency injection
    - Error handling and logging  
    - Duplicate prevention
    - Performance optimization
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    @contextmanager
    def get_session(self):
        """Create database session with proper cleanup."""
        with Session(engine) as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise
            finally:
                session.close()
    
    async def aggregate_minutely_data(self, target_time: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Aggregate ANPR data for the last completed minute.
        
        Args:
            target_time: Specific minute to aggregate (defaults to last completed minute)
            
        Returns:
            dict: Aggregation results with statistics
        """
        if target_time is None:
            now = datetime.now()
            # Get last completed minute (truncate to minute boundary)
            target_time = now.replace(second=0, microsecond=0) - timedelta(minutes=1)
        
        minute_start = target_time
        minute_end = minute_start + timedelta(minutes=1)
        
        with self.get_session() as session:
            # Check for existing records to prevent duplicates
            existing_count = session.exec(
                select(func.count()).select_from(ANPRMinutely)
                .where(ANPRMinutely.created_at == minute_start)
            ).one()
            
            if existing_count > 0:
                self.logger.info(f"Minutely aggregation for {minute_start} already exists, skipping")
                return {"status": "skipped", "reason": "already_exists", "minute": minute_start}
            
            # Aggregate ANPRData by cam_number for the target minute
            aggregation_query = select(
                ANPRData.cam_number,
                func.count(ANPRData.id).label('count')
            ).where(
                ANPRData.created_at >= minute_start,
                ANPRData.created_at < minute_end
            ).group_by(ANPRData.cam_number)
            
            results = session.exec(aggregation_query).all()
            
            # Insert aggregated records
            inserted_count = 0
            total_detections = 0
            for cam_number, count in results:
                minutely_record = ANPRMinutely(
                    cam_number=cam_number,
                    count=count,
                    created_at=minute_start,
                    updated_at=datetime.now()
                )
                session.add(minutely_record)
                inserted_count += 1
                total_detections += count
            
            session.commit()
            
            self.logger.info(
                f"Minutely aggregation completed: {inserted_count} cameras processed for {minute_start}"
            )
            
            return {
                "status": "success",
                "minute": minute_start,
                "cameras_processed": inserted_count,
                "total_detections": total_detections
            }
    
    async def aggregate_hourly_data(self, target_time: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Aggregate ANPR data for the last completed hour.
        
        Args:
            target_time: Specific hour to aggregate (defaults to last completed hour)
            
        Returns:
            dict: Aggregation results with statistics
        """
        if target_time is None:
            now = datetime.now()
            # Get last completed hour (truncate to hour boundary)
            target_time = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
        
        hour_start = target_time
        hour_end = hour_start + timedelta(hours=1)
        
        with self.get_session() as session:
            # Check for existing records
            existing_count = session.exec(
                select(func.count()).select_from(ANPRHourly)
                .where(ANPRHourly.created_at == hour_start)
            ).one()
            
            if existing_count > 0:
                self.logger.info(f"Hourly aggregation for {hour_start} already exists, skipping")
                return {"status": "skipped", "reason": "already_exists", "hour": hour_start}
            
            # Aggregate ANPRData by cam_number for the target hour
            aggregation_query = select(
                ANPRData.cam_number,
                func.count(ANPRData.id).label('count')
            ).where(
                ANPRData.created_at >= hour_start,
                ANPRData.created_at < hour_end
            ).group_by(ANPRData.cam_number)
            
            results = session.exec(aggregation_query).all()
            
            # Insert aggregated records
            inserted_count = 0
            total_detections = 0
            for cam_number, count in results:
                hourly_record = ANPRHourly(
                    cam_number=cam_number,
                    count=count,
                    created_at=hour_start,
                    updated_at=datetime.now()
                )
                session.add(hourly_record)
                inserted_count += 1
                total_detections += count
            
            session.commit()
            
            self.logger.info(
                f"Hourly aggregation completed: {inserted_count} cameras processed for {hour_start}"
            )
            
            return {
                "status": "success",
                "hour": hour_start,
                "cameras_processed": inserted_count,
                "total_detections": total_detections
            }
    
    async def aggregate_daily_data(self, target_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Aggregate ANPR data for the last completed day.
        
        Args:
            target_date: Specific date to aggregate (defaults to yesterday)
            
        Returns:
            dict: Aggregation results with statistics
        """
        if target_date is None:
            now = datetime.now()
            # Get yesterday (previous completed day)
            target_date = (now.replace(hour=0, minute=0, second=0, microsecond=0) 
                          - timedelta(days=1))
        
        day_start = target_date
        day_end = day_start + timedelta(days=1)
        
        with self.get_session() as session:
            # Check for existing records
            existing_count = session.exec(
                select(func.count()).select_from(ANPRDaily)
                .where(ANPRDaily.created_at == day_start)
            ).one()
            
            if existing_count > 0:
                self.logger.info(f"Daily aggregation for {day_start.date()} already exists, skipping")
                return {"status": "skipped", "reason": "already_exists", "date": day_start}
            
            # Aggregate ANPRData by cam_number for the target day
            aggregation_query = select(
                ANPRData.cam_number,
                func.count(ANPRData.id).label('count')
            ).where(
                ANPRData.created_at >= day_start,
                ANPRData.created_at < day_end
            ).group_by(ANPRData.cam_number)
            
            results = session.exec(aggregation_query).all()
            
            # Insert aggregated records
            inserted_count = 0
            total_detections = 0
            for cam_number, count in results:
                daily_record = ANPRDaily(
                    cam_number=cam_number,
                    count=count,
                    created_at=day_start,
                    updated_at=datetime.now()
                )
                session.add(daily_record)
                inserted_count += 1
                total_detections += count
            
            session.commit()
            
            self.logger.info(
                f"Daily aggregation completed: {inserted_count} cameras processed for {day_start.date()}"
            )
            
            return {
                "status": "success",
                "date": day_start,
                "cameras_processed": inserted_count,
                "total_detections": total_detections
            }
    
    async def get_aggregation_health(self) -> Dict[str, Any]:
        """Get health status of aggregation system."""
        with self.get_session() as session:
            # Check recent aggregation activity
            now = datetime.now()
            
            # Check minutely data (last 10 minutes)
            minutely_count = session.exec(
                select(func.count()).select_from(ANPRMinutely)
                .where(ANPRMinutely.created_at >= now - timedelta(minutes=10))
            ).one()
            
            # Check hourly data (last 24 hours)
            hourly_count = session.exec(
                select(func.count()).select_from(ANPRHourly)
                .where(ANPRHourly.created_at >= now - timedelta(hours=24))
            ).one()
            
            # Check daily data (last 7 days)
            daily_count = session.exec(
                select(func.count()).select_from(ANPRDaily)
                .where(ANPRDaily.created_at >= now - timedelta(days=7))
            ).one()
            
            return {
                "status": "healthy",
                "minutely_records_last_10min": minutely_count,
                "hourly_records_last_24h": hourly_count,
                "daily_records_last_7days": daily_count,
                "last_check": now
            }
    
    async def backfill_aggregations(
        self, 
        start_date: datetime, 
        end_date: datetime, 
        period_type: str = "daily"
    ) -> Dict[str, Any]:
        """
        Backfill aggregations for a date range.
        Use with caution - can be resource intensive.
        
        Args:
            start_date: Start date for backfill
            end_date: End date for backfill
            period_type: Type of aggregation ("minutely", "hourly", "daily")
            
        Returns:
            dict: Backfill results with statistics
        """
        self.logger.info(f"Starting {period_type} backfill from {start_date} to {end_date}")
        
        results = {
            "status": "success",
            "period_type": period_type,
            "start_date": start_date,
            "end_date": end_date,
            "processed_periods": 0,
            "total_cameras": 0,
            "total_detections": 0,
            "errors": []
        }
        
        current_date = start_date
        
        try:
            while current_date < end_date:
                try:
                    if period_type == "minutely":
                        result = await self.aggregate_minutely_data(current_date)
                        current_date += timedelta(minutes=1)
                    elif period_type == "hourly":
                        result = await self.aggregate_hourly_data(current_date)
                        current_date += timedelta(hours=1)
                    elif period_type == "daily":
                        result = await self.aggregate_daily_data(current_date)
                        current_date += timedelta(days=1)
                    else:
                        raise ValueError(f"Invalid period_type: {period_type}")
                    
                    if result["status"] == "success":
                        results["processed_periods"] += 1
                        results["total_cameras"] += result.get("cameras_processed", 0)
                        results["total_detections"] += result.get("total_detections", 0)
                    
                except Exception as e:
                    error_msg = f"Error processing {current_date}: {str(e)}"
                    self.logger.error(error_msg)
                    results["errors"].append(error_msg)
                    # Continue with next period despite error
                    if period_type == "minutely":
                        current_date += timedelta(minutes=1)
                    elif period_type == "hourly":
                        current_date += timedelta(hours=1)
                    else:
                        current_date += timedelta(days=1)
            
            self.logger.info(
                f"Backfill completed: {results['processed_periods']} periods processed, "
                f"{len(results['errors'])} errors"
            )
            
        except Exception as e:
            results["status"] = "error"
            results["error"] = str(e)
            self.logger.error(f"Backfill failed: {str(e)}")
        
        return results


# Global service instance
anpr_aggregation_service = ANPRAggregationService()
