"""
ANPR Data Aggregation Service

This module handles the aggregation of ANPR data into time-based summaries.
It provides functionality for minutely, hourly, and daily aggregations following
FastAPI + SQLModel + APScheduler patterns.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, TypeVar
from sqlmodel import Session, select, func
from sqlalchemy import text
import logging
from contextlib import contextmanager

from app.core.db import engine
from app.models.models import ANPRData, ANPRMinutely, ANPRHourly, ANPRDaily
from app.core.logger import app_logger, aggregation_perf_logger

# Type variable for generic batching
T = TypeVar('T')

class ANPRAggregationService:
    """
    Service class for aggregating ANPR data into time-based summaries.
    
    Handles minutely, hourly, and daily aggregations following the patterns:
    - Session management via dependency injection
    - Error handling and logging  
    - Duplicate prevention
    - Performance optimization
    - Query batching to prevent PostgreSQL parameter limit issues
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.max_batch_size = 1000  # Safe limit under PostgreSQL's 65535 parameter limit
    
    def batch_process(self, items: List[T], batch_size: int = None) -> List[List[T]]:
        """
        Split large lists into manageable batches to avoid PostgreSQL parameter limits.
        
        Args:
            items: List of items to batch
            batch_size: Size of each batch (defaults to max_batch_size)
            
        Returns:
            List of batched item lists
        """
        if batch_size is None:
            batch_size = self.max_batch_size
            
        if len(items) <= batch_size:
            return [items] if items else []
            
        return [items[i:i + batch_size] for i in range(0, len(items), batch_size)]
    
    def validate_query_parameters(self, query_description: str, param_count: int) -> bool:
        """
        Validate that query parameters don't exceed PostgreSQL limits.
        
        Args:
            query_description: Description of the query for logging
            param_count: Number of parameters in the query
            
        Returns:
            True if parameters are within safe limits, False otherwise
        """
        if param_count > 60000:  # Safety margin under 65535
            app_logger.warning(
                f"⚠️ {query_description} parameter count ({param_count}) approaching PostgreSQL limit"
            )
            return False
        elif param_count > 65535:
            app_logger.error(
                f"❌ {query_description} parameter count ({param_count}) exceeds PostgreSQL limit"
            )
            return False
        
        return True
    
    def log_query_performance(self, query_description: str, execution_time: float, param_count: int):
        """
        Log query performance metrics for ANPR system optimization.
        
        Args:
            query_description: Description of the query
            execution_time: Query execution time in seconds
            param_count: Number of parameters used
        """
        # Log to performance logger for detailed analysis
        aggregation_perf_logger.info(
            f"{query_description} - {execution_time:.3f}s - {param_count} params"
        )
        
        # Log warnings/alerts to main logger
        if execution_time > 5.0:  # Slow query threshold
            app_logger.warning(
                f"🐌 Slow ANPR query detected: {query_description} - "
                f"{execution_time:.2f}s, {param_count} params"
            )
        
        if param_count > 10000:
            app_logger.info(
                f"📊 Large parameter query: {query_description} - "
                f"{param_count} params, {execution_time:.2f}s"
            )
            
        # Production optimization alerts
        if execution_time > 10.0:
            app_logger.error(
                f"🚨 Critical slow query - TMS performance impact: {query_description} - "
                f"{execution_time:.2f}s"
            )
    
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
    
    async def aggregate_minutely_data_safe(self, target_time: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Safe wrapper for minutely aggregation with parameter limit protection.
        
        Args:
            target_time: Specific minute to aggregate (defaults to last completed minute)
            
        Returns:
            dict: Aggregation results with enhanced error handling
        """
        try:
            start_time = datetime.now()
            
            # First, check if we might have a parameter limit issue
            with self.get_session() as session:
                if target_time is None:
                    now = datetime.now()
                    target_time = now.replace(second=0, microsecond=0) - timedelta(minutes=1)
                
                minute_start = target_time
                minute_end = minute_start + timedelta(minutes=1)
                
                # Check the potential size of data we'll be processing
                data_count = session.exec(
                    select(func.count()).select_from(ANPRData)
                    .where(
                        ANPRData.created_at >= minute_start,
                        ANPRData.created_at < minute_end
                    )
                ).one()
                
                if data_count > 50000:  # Large dataset threshold
                    app_logger.warning(
                        f"⚠️ Large minutely dataset detected: {data_count} records for {minute_start}"
                    )
                    return await self.aggregate_minutely_data_batched(target_time)
                
                # For smaller datasets, use the original method
                result = await self.aggregate_minutely_data(target_time)
                
                # Log performance metrics
                execution_time = (datetime.now() - start_time).total_seconds()
                self.log_query_performance("Minutely aggregation", execution_time, data_count)
                
                return result
                
        except Exception as e:
            error_msg = str(e)
            if "number of parameters must be between 0 and 65535" in error_msg:
                app_logger.error("❌ Parameter limit exceeded in minutely aggregation - switching to batch mode")
                return {"status": "parameter_limit_error", "error": error_msg}
            else:
                app_logger.error(f"❌ Error in safe minutely aggregation: {error_msg}")
                raise
    
    async def aggregate_minutely_data_batched(self, target_time: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Batched version of minutely aggregation for large datasets.
        
        Args:
            target_time: Specific minute to aggregate (defaults to last completed minute)
            
        Returns:
            dict: Aggregation results with batch processing
        """
        if target_time is None:
            now = datetime.now()
            target_time = now.replace(second=0, microsecond=0) - timedelta(minutes=1)
        
        minute_start = target_time
        minute_end = minute_start + timedelta(minutes=1)
        
        with self.get_session() as session:
            # Check for existing records
            existing_count = session.exec(
                select(func.count()).select_from(ANPRMinutely)
                .where(ANPRMinutely.created_at == minute_start)
            ).one()
            
            if existing_count > 0:
                return {"status": "skipped", "reason": "already_exists", "minute": minute_start}
            
            # Get unique camera numbers first to batch process
            camera_query = select(ANPRData.cam_number).distinct().where(
                ANPRData.created_at >= minute_start,
                ANPRData.created_at < minute_end
            )
            camera_numbers = list(session.exec(camera_query).all())
            
            app_logger.info(f"Processing {len(camera_numbers)} cameras in batches for {minute_start}")
            
            # Process cameras in batches
            camera_batches = self.batch_process(camera_numbers, batch_size=100)
            total_detections = 0
            total_cameras = 0
            
            for batch_num, camera_batch in enumerate(camera_batches):
                app_logger.debug(f"Processing camera batch {batch_num + 1}/{len(camera_batches)}")
                
                # Aggregate for this batch of cameras
                aggregation_query = select(
                    ANPRData.cam_number,
                    func.count(ANPRData.id).label('count')
                ).where(
                    ANPRData.created_at >= minute_start,
                    ANPRData.created_at < minute_end,
                    ANPRData.cam_number.in_(camera_batch)
                ).group_by(ANPRData.cam_number)
                
                results = session.exec(aggregation_query).all()
                
                # Insert batch results
                for cam_number, count in results:
                    minutely_record = ANPRMinutely(
                        cam_number=cam_number,
                        count=count,
                        created_at=minute_start,
                        updated_at=datetime.now()
                    )
                    session.add(minutely_record)
                    total_cameras += 1
                    total_detections += count
                
                # Commit each batch to avoid large transactions
                session.commit()
            
            app_logger.info(
                f"Batched minutely aggregation completed: {total_cameras} cameras processed for {minute_start}"
            )
            
            return {
                "status": "success",
                "minute": minute_start,
                "cameras_processed": total_cameras,
                "total_detections": total_detections,
                "batch_mode": True
            }
    
    async def emergency_batch_processing(self) -> Dict[str, Any]:
        """
        Emergency batch processing for when parameter limits are exceeded.
        
        Returns:
            dict: Emergency processing results
        """
        app_logger.critical("🚨 Emergency batch processing activated - ANPR system under stress")
        
        try:
            # Process the last few minutes with forced batching
            now = datetime.now()
            results = []
            
            for i in range(5):  # Process last 5 minutes
                target_time = now.replace(second=0, microsecond=0) - timedelta(minutes=i+1)
                result = await self.aggregate_minutely_data_batched(target_time)
                results.append(result)
                
                if result["status"] == "success":
                    app_logger.info(f"✅ Emergency processing successful for {target_time}")
            
            return {
                "status": "emergency_completed",
                "processed_minutes": len([r for r in results if r["status"] == "success"]),
                "total_attempts": len(results)
            }
            
        except Exception as e:
            app_logger.critical(f"🚨 Emergency batch processing failed: {str(e)}")
            return {"status": "emergency_failed", "error": str(e)}
    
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
