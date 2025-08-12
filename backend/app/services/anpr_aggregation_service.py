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

    async def backfill_historical_data(
        self, 
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        batch_size: int = 1  # days per batch
    ) -> Dict[str, Any]:
        """
        One-time historical backfill for existing ANPR data.
        
        This method processes historical data from the earliest record up to 
        the point where live aggregation began (2025-08-11).
        
        Args:
            start_date: Start date for backfill (defaults to earliest ANPR record)
            end_date: End date for backfill (defaults to 2025-08-10 23:59:59)
            batch_size: Number of days to process in each batch
            
        Returns:
            dict: Detailed results with progress information
        """
        if start_date is None:
            # Default to earliest record in database
            start_date = datetime(2025, 2, 13, 0, 0, 0)
            
        if end_date is None:
            # Default to day before live system started (avoid conflicts)
            end_date = datetime(2025, 8, 10, 23, 59, 59)
            
        self.logger.info(
            f"🚀 Starting historical ANPR data backfill from {start_date.date()} to {end_date.date()}"
        )
        
        total_days = (end_date.date() - start_date.date()).days + 1
        results = {
            "status": "in_progress",
            "start_date": start_date,
            "end_date": end_date,
            "total_days": total_days,
            "processed_days": 0,
            "skipped_days": 0,
            "failed_days": 0,
            "failed_days_list": [],
            "total_records_processed": 0,
            "processing_summary": {}
        }
        
        try:
            current_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
            
            while current_date.date() <= end_date.date():
                day_start = current_date
                day_end = day_start + timedelta(days=1)
                
                self.logger.info(f"📅 Processing historical data for {current_date.date()}")
                
                # Check if this day already has aggregated data
                if await self._day_already_processed(current_date):
                    self.logger.info(f"⏭️  Day {current_date.date()} already processed, skipping")
                    results["skipped_days"] += 1
                    current_date = day_end
                    continue
                
                # Check if day has source data
                daily_record_count = await self._get_daily_record_count(day_start, day_end)
                if daily_record_count == 0:
                    self.logger.info(f"📋 No ANPR data found for {current_date.date()}, skipping")
                    results["skipped_days"] += 1
                    current_date = day_end
                    continue
                
                try:
                    day_results = await self._process_historical_day(current_date, daily_record_count)
                    
                    if day_results["status"] == "success":
                        results["processed_days"] += 1
                        results["total_records_processed"] += daily_record_count
                        results["processing_summary"][current_date.strftime("%Y-%m-%d")] = {
                            "records": daily_record_count,
                            "minutely_aggregations": day_results.get("minutely_count", 0),
                            "hourly_aggregations": day_results.get("hourly_count", 0),
                            "daily_aggregations": day_results.get("daily_count", 0),
                            "processing_time": day_results.get("processing_time", 0)
                        }
                        
                        self.logger.info(
                            f"✅ Successfully processed {current_date.date()}: "
                            f"{daily_record_count:,} records → "
                            f"{day_results.get('minutely_count', 0)} minutely, "
                            f"{day_results.get('hourly_count', 0)} hourly, "
                            f"{day_results.get('daily_count', 0)} daily aggregations"
                        )
                    else:
                        results["failed_days"] += 1
                        results["failed_days_list"].append({
                            "date": current_date.strftime("%Y-%m-%d"),
                            "error": day_results.get("error", "Unknown error")
                        })
                        self.logger.error(f"❌ Failed to process {current_date.date()}: {day_results.get('error')}")
                
                except Exception as day_error:
                    results["failed_days"] += 1
                    results["failed_days_list"].append({
                        "date": current_date.strftime("%Y-%m-%d"),
                        "error": str(day_error)
                    })
                    self.logger.error(f"❌ Exception processing {current_date.date()}: {str(day_error)}")
                
                # Progress reporting
                progress_pct = ((results["processed_days"] + results["skipped_days"] + results["failed_days"]) / total_days) * 100
                self.logger.info(
                    f"📊 Progress: {progress_pct:.1f}% "
                    f"({results['processed_days']} processed, "
                    f"{results['skipped_days']} skipped, "
                    f"{results['failed_days']} failed)"
                )
                
                current_date = day_end
            
            # Final status determination
            if results["failed_days"] == 0:
                results["status"] = "completed_successfully"
            elif results["processed_days"] > 0:
                results["status"] = "completed_with_errors"
            else:
                results["status"] = "failed"
            
            self.logger.info(
                f"🏁 Historical backfill completed: "
                f"{results['processed_days']}/{total_days} days processed successfully, "
                f"{results['total_records_processed']:,} total records processed"
            )
            
        except Exception as e:
            results["status"] = "error"
            results["error"] = str(e)
            self.logger.error(f"❌ Historical backfill failed: {str(e)}", exc_info=True)
        
        return results

    async def _day_already_processed(self, target_date: datetime) -> bool:
        """Check if a day already has aggregated data."""
        day_start = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
        
        with self.get_session() as session:
            # Check if daily aggregation exists
            daily_count = session.exec(
                select(func.count()).select_from(ANPRDaily)
                .where(ANPRDaily.created_at == day_start)
            ).one()
            
            return daily_count > 0

    async def _get_daily_record_count(self, day_start: datetime, day_end: datetime) -> int:
        """Get count of ANPR records for a specific day."""
        with self.get_session() as session:
            count = session.exec(
                select(func.count()).select_from(ANPRData)
                .where(
                    ANPRData.created_at >= day_start,
                    ANPRData.created_at < day_end
                )
            ).one()
            return count

    async def _process_historical_day(self, target_date: datetime, expected_records: int) -> Dict[str, Any]:
        """
        Process all aggregations for a single historical day.
        
        Args:
            target_date: The date to process (at 00:00:00)
            expected_records: Expected number of records for validation
            
        Returns:
            dict: Processing results for the day
        """
        start_time = datetime.now()
        day_start = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
        
        results = {
            "status": "in_progress",
            "date": target_date,
            "expected_records": expected_records,
            "minutely_count": 0,
            "hourly_count": 0,
            "daily_count": 0
        }
        
        try:
            # Step 1: Process minutely aggregations for the day (1440 minutes)
            self.logger.info(f"  🔄 Processing minutely aggregations for {target_date.date()}")
            minutely_results = await self._process_day_minutely(day_start)
            results["minutely_count"] = minutely_results.get("processed_minutes", 0)
            
            if minutely_results["status"] != "success":
                results["status"] = "failed"
                results["error"] = f"Minutely processing failed: {minutely_results.get('error')}"
                return results
            
            # Step 2: Process hourly aggregations for the day (24 hours)
            self.logger.info(f"  🔄 Processing hourly aggregations for {target_date.date()}")
            hourly_results = await self._process_day_hourly(day_start)
            results["hourly_count"] = hourly_results.get("processed_hours", 0)
            
            if hourly_results["status"] != "success":
                results["status"] = "failed"
                results["error"] = f"Hourly processing failed: {hourly_results.get('error')}"
                return results
            
            # Step 3: Process daily aggregation
            self.logger.info(f"  🔄 Processing daily aggregation for {target_date.date()}")
            daily_results = await self.aggregate_daily_data(day_start)
            results["daily_count"] = 1 if daily_results["status"] == "success" else 0
            
            if daily_results["status"] not in ["success", "skipped"]:
                results["status"] = "failed"
                results["error"] = f"Daily processing failed: {daily_results.get('error')}"
                return results
            
            # Success!
            results["status"] = "success"
            processing_time = (datetime.now() - start_time).total_seconds()
            results["processing_time"] = processing_time
            
        except Exception as e:
            results["status"] = "failed"
            results["error"] = str(e)
        
        return results

    async def _process_day_minutely(self, day_start: datetime) -> Dict[str, Any]:
        """Process all 1440 minutes for a single day."""
        results = {
            "status": "in_progress",
            "processed_minutes": 0,
            "skipped_minutes": 0,
            "failed_minutes": 0
        }
        
        try:
            current_minute = day_start
            day_end = day_start + timedelta(days=1)
            
            while current_minute < day_end:
                minute_result = await self.aggregate_minutely_data(current_minute)
                
                if minute_result["status"] == "success":
                    results["processed_minutes"] += 1
                elif minute_result["status"] == "skipped":
                    results["skipped_minutes"] += 1
                else:
                    results["failed_minutes"] += 1
                    self.logger.warning(f"Failed minutely aggregation for {current_minute}: {minute_result.get('error')}")
                
                current_minute += timedelta(minutes=1)
            
            results["status"] = "success" if results["failed_minutes"] == 0 else "partial_success"
            
        except Exception as e:
            results["status"] = "failed"
            results["error"] = str(e)
        
        return results

    async def _process_day_hourly(self, day_start: datetime) -> Dict[str, Any]:
        """Process all 24 hours for a single day."""
        results = {
            "status": "in_progress",
            "processed_hours": 0,
            "skipped_hours": 0,
            "failed_hours": 0
        }
        
        try:
            current_hour = day_start
            day_end = day_start + timedelta(days=1)
            
            while current_hour < day_end:
                hour_result = await self.aggregate_hourly_data(current_hour)
                
                if hour_result["status"] == "success":
                    results["processed_hours"] += 1
                elif hour_result["status"] == "skipped":
                    results["skipped_hours"] += 1
                else:
                    results["failed_hours"] += 1
                    self.logger.warning(f"Failed hourly aggregation for {current_hour}: {hour_result.get('error')}")
                
                current_hour += timedelta(hours=1)
            
            results["status"] = "success" if results["failed_hours"] == 0 else "partial_success"
            
        except Exception as e:
            results["status"] = "failed"
            results["error"] = str(e)
        
        return results


# Global service instance
anpr_aggregation_service = ANPRAggregationService()
