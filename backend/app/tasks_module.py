# app/tasks.py
import asyncio
from datetime import datetime, timedelta

from pymongo import MongoClient
from sqlmodel import Session, select, and_, func

# Optional import for pyodbc - gracefully handle missing ODBC driver
try:
    import pyodbc
    PYODBC_AVAILABLE = True
except ImportError:
    PYODBC_AVAILABLE = False
    pyodbc = None

from app.core.config import settings
from app.core.db import engine
from app.core.logger import app_logger
from app.models.models import (
    ANPRData,
    Roads,
)
from app.request_api import GoogleRoutesAPIv2

# Import optimized ANPR function
try:
    from app.tasks_optimized import update_anpr_data_optimized
    OPTIMIZED_AVAILABLE = True
except ImportError:
    OPTIMIZED_AVAILABLE = False
    app_logger.warning("Optimized ANPR function not available, using standard implementation")

# Time constraints for road updates
START_HOUR = 8  # 8:00 AM
END_HOUR = 20    # 8:00 PM


def update_anpr_data_best_available():
    """
    Update ANPR data using the best available method.
    Automatically chooses between optimized multi-threaded version or standard version.
    """
    if OPTIMIZED_AVAILABLE:
        app_logger.info("🚀 Using optimized multi-threaded ANPR data update")
        return update_anpr_data_optimized()
    else:
        app_logger.info("📋 Using standard ANPR data update")
        return update_anpr_data()





def update_anpr_data():
    """
    Fetch latest ANPR data from MSSQL database and insert into PostgreSQL.
    Uses optimized bulk duplicate checking to avoid N+1 query problems.
    
    MSSQL Schema:
    - ReadingID (bigint, not null) - Primary key
    - Plate (varchar(20), null) - License plate number
    - Date (date, null) - Date of reading
    - Time (time(7), null) - Time of reading
    - CameraID (int, null) - Camera identifier
    """
    start_time = datetime.now()
    app_logger.info("Starting optimized ANPR data update from MSSQL")
    
    if not PYODBC_AVAILABLE:
        app_logger.warning("❌ ANPR data update skipped: pyodbc not available (ODBC driver not installed)")
        return
    
    mssql_conn = None
    pg_session = None
    
    try:
        # Connect to MSSQL database
        connection_string = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER={settings.MSSQL_SERVER};'
            f'DATABASE={settings.MSSQL_DB};'
            f'UID={settings.MSSQL_USER};'
            f'PWD={settings.MSSQL_PASSWORD}'
        )
        
        app_logger.info(f"Connecting to MSSQL server: {settings.MSSQL_SERVER}")
        mssql_conn = pyodbc.connect(connection_string)
        mssql_cursor = mssql_conn.cursor()
        
        # Create PostgreSQL session
        pg_session = Session(engine)
        
        # Get the latest read_id from our PostgreSQL table to know where to start
        latest_record = pg_session.exec(
            select(ANPRData)
            .order_by(ANPRData.read_id.desc())
            .limit(1)
        ).first()
        
        last_read_id = latest_record.read_id if latest_record else 0
        app_logger.info(f"Last processed ReadingID: {last_read_id}")
        
        # Query MSSQL for new records using the correct schema
        # Map MSSQL columns: ReadingID, Plate, Date, Time, CameraID
        # TODO: Replace [YourTableName] with the actual MSSQL table name
        mssql_query = """
        SELECT ReadingID, Plate, Date, Time, CameraID
        FROM [dbo].[Vw_ReadingData2]
        WHERE ReadingID > ?
        ORDER BY ReadingID ASC
        """
        
        app_logger.info(f"Fetching MSSQL records with ReadingID > {last_read_id}")
        mssql_cursor.execute(mssql_query, (last_read_id,))
        
        # Optimized batch processing with bulk duplicate checking
        fetch_batch_size = 500  # Increased from 100 for better performance
        insert_batch_size = 200  # Optimal for bulk inserts
        total_fetched = 0
        total_inserted = 0
        total_skipped = 0
        
        while True:
            # Fetch records in larger batches from MSSQL
            rows = mssql_cursor.fetchmany(fetch_batch_size)
            if not rows:
                break
            
            total_fetched += len(rows)
            app_logger.info(f"Fetched {len(rows)} records from MSSQL (total: {total_fetched})")
            
            # Extract all read_ids from this batch for bulk duplicate check
            batch_read_ids = [row[0] for row in rows]  # ReadingID is first column
            
            # Bulk check for existing records in PostgreSQL
            existing_read_ids = set()
            if batch_read_ids:
                existing_records = pg_session.exec(
                    select(ANPRData.read_id).where(ANPRData.read_id.in_(batch_read_ids)).distinct()
                ).all()
                existing_read_ids = set(existing_records)
            
            # Process rows and filter out duplicates
            new_records = []
            seen_in_batch = set()  # Track duplicates within the current batch
            
            for row in rows:
                reading_id, plate, date_part, time_part, camera_id = row
                
                # Skip if already exists in database or already processed in this batch
                if reading_id in existing_read_ids or reading_id in seen_in_batch:
                    total_skipped += 1
                    continue
                
                seen_in_batch.add(reading_id)
                
                # Combine date and time into datetime if both are available
                created_at = datetime.now()  # Default fallback
                if date_part and time_part:
                    created_at = datetime.combine(date_part, time_part)
                elif date_part:
                    created_at = datetime.combine(date_part, datetime.min.time())
                
                # Handle null values with defaults
                plate_number = plate if plate else ""
                cam_number = camera_id if camera_id is not None else 0
                
                # Create new ANPRData record
                anpr_record = ANPRData(
                    read_id=reading_id,
                    cam_number=cam_number,
                    plate_number=plate_number,
                    created_at=created_at,
                    updated_at=datetime.now()
                )
                
                new_records.append(anpr_record)
                
                # Insert in smaller batches to balance memory and performance
                if len(new_records) >= insert_batch_size:
                    try:
                        pg_session.add_all(new_records)
                        pg_session.commit()
                        total_inserted += len(new_records)
                        app_logger.info(f"Inserted batch of {len(new_records)} records (total: {total_inserted})")
                    except Exception as insert_error:
                        pg_session.rollback()
                        app_logger.warning(f"Bulk insert failed, trying individual inserts: {insert_error}")
                        
                        # Try inserting records one by one to handle any remaining duplicates
                        individual_inserted = 0
                        for record in new_records:
                            try:
                                pg_session.add(record)
                                pg_session.commit()
                                individual_inserted += 1
                            except Exception as single_error:
                                pg_session.rollback()
                                if "duplicate" in str(single_error).lower() or "unique" in str(single_error).lower():
                                    total_skipped += 1
                                    app_logger.debug(f"Skipped duplicate read_id {record.read_id}")
                                else:
                                    app_logger.error(f"Error inserting record {record.read_id}: {single_error}")
                        
                        total_inserted += individual_inserted
                        app_logger.info(f"Inserted {individual_inserted} records individually (total: {total_inserted})")
                    
                    new_records = []
            
            # Insert remaining records from this fetch batch
            if new_records:
                try:
                    pg_session.add_all(new_records)
                    pg_session.commit()
                    total_inserted += len(new_records)
                    app_logger.info(f"Inserted final batch of {len(new_records)} records (total: {total_inserted})")
                except Exception as insert_error:
                    pg_session.rollback()
                    app_logger.warning(f"Final bulk insert failed, trying individual inserts: {insert_error}")
                    
                    # Try inserting records one by one to handle any remaining duplicates
                    individual_inserted = 0
                    for record in new_records:
                        try:
                            pg_session.add(record)
                            pg_session.commit()
                            individual_inserted += 1
                        except Exception as single_error:
                            pg_session.rollback()
                            if "duplicate" in str(single_error).lower() or "unique" in str(single_error).lower():
                                total_skipped += 1
                                app_logger.debug(f"Skipped duplicate read_id {record.read_id}")
                            else:
                                app_logger.error(f"Error inserting record {record.read_id}: {single_error}")
                    
                    total_inserted += individual_inserted
                    app_logger.info(f"Inserted {individual_inserted} records individually (total: {total_inserted})")
        
        # Calculate execution time and log performance metrics
        execution_time = datetime.now() - start_time
        app_logger.info(f"✅ ANPR data update completed successfully!")
        app_logger.info(f"📊 Performance metrics:")
        app_logger.info(f"   • Total fetched: {total_fetched} records")
        app_logger.info(f"   • Total inserted: {total_inserted} records")
        app_logger.info(f"   • Total skipped (duplicates): {total_skipped} records")
        app_logger.info(f"   • Execution time: {execution_time.total_seconds():.2f} seconds")
        app_logger.info(f"   • Processing rate: {total_fetched / execution_time.total_seconds():.1f} records/second")
        
    except Exception as e:
        # Handle both pyodbc errors and general exceptions
        error_message = str(e)
        if PYODBC_AVAILABLE and 'pyodbc' in error_message.lower():
            app_logger.error(f"❌ MSSQL connection error: {error_message}")
        else:
            app_logger.error(f"❌ Error updating ANPR data: {error_message}")
        
        if pg_session:
            pg_session.rollback()
    finally:
        # Clean up connections
        if mssql_conn:
            mssql_conn.close()
            app_logger.debug("MSSQL connection closed")
        if pg_session:
            pg_session.close()



def monitor_all_roads_traffic():
    """
    Monitor traffic for all roads in the database using Google Routes API v2.
    This function runs every 15 minutes to get current traffic conditions
    and store them in the database.
    Only runs between 7:00 AM and 9:00 PM.
    """
    # Check if current time is within operational hours (7 AM - 9 PM)
    current_hour = datetime.now().hour
    if not (7 <= current_hour < 21):
        app_logger.info(f"Traffic monitoring skipped - outside operational hours (7 AM - 9 PM). Current time: {current_hour}:00")
        return
    
    app_logger.info("Starting scheduled traffic monitoring for all roads")
    
    try:
        session = Session(engine)
    except Exception as e:
        app_logger.error(f"❌ Failed to create database session: {str(e)}")
        return
    
    try:
        # Get all roads from database
        roads = session.exec(select(Roads)).all()
        
        if not roads:
            app_logger.warning("No roads found in database for traffic monitoring")
            return
        
        app_logger.info(f"Found {len(roads)} roads to monitor")
        
        # Prepare roads list for batch monitoring
        roads_list = []
        for road in roads:
            # Validate coordinates format
            if (road.start_location and road.end_location and 
                ',' in road.start_location and ',' in road.end_location):
                try:
                    # Test parsing coordinates
                    start_parts = road.start_location.split(',')
                    end_parts = road.end_location.split(',')
                    if len(start_parts) == 2 and len(end_parts) == 2:
                        float(start_parts[0].strip())
                        float(start_parts[1].strip())
                        float(end_parts[0].strip())
                        float(end_parts[1].strip())
                        
                        roads_list.append({
                            "name": road.road_name,
                            "start": road.start_location,
                            "end": road.end_location,
                            "road_id": road.id
                        })
                except (ValueError, IndexError) as e:
                    app_logger.warning(f"Skipping road '{road.road_name}' with invalid coordinates: {str(e)}")
                    continue
            else:
                app_logger.warning(f"Skipping road '{road.road_name}' with missing coordinates")
        
        if not roads_list:
            app_logger.error("No valid roads found for traffic monitoring")
            return
        
        app_logger.info(f"Monitoring traffic for {len(roads_list)} valid roads")
        
        # Create GoogleRoutesAPIv2 instance
        api = GoogleRoutesAPIv2()
        
        # Monitor roads in batches to avoid API limits
        batch_size = 20  # Process 20 roads at a time
        total_processed = 0
        total_jams = 0
        total_api_calls = 0
        
        for i in range(0, len(roads_list), batch_size):
            batch = roads_list[i:i + batch_size]
            batch_number = (i // batch_size) + 1
            total_batches = (len(roads_list) + batch_size - 1) // batch_size
            
            app_logger.info(f"Processing batch {batch_number}/{total_batches} ({len(batch)} roads)")
            
            try:
                # Monitor batch
                batch_results = api.batch_monitor_roads(batch)
                
                # Update totals
                total_processed += batch_results["processed_roads"]
                total_jams += batch_results["jammed_roads"] 
                total_api_calls += batch_results["api_calls_used"]
                
                # Log batch results
                app_logger.info(f"Batch {batch_number} completed:")
                app_logger.info(f"  • Processed: {batch_results['processed_roads']}/{len(batch)} roads")
                app_logger.info(f"  • Jams detected: {batch_results['jammed_roads']}")
                app_logger.info(f"  • API calls used: {batch_results['api_calls_used']}")
                
                # Log worst jams in this batch
                if batch_results["worst_jams"]:
                    app_logger.warning(f"🚨 Traffic jams detected in batch {batch_number}:")
                    for jam in batch_results["worst_jams"][:3]:  # Top 3 jams
                        app_logger.warning(f"  • {jam['road_name']}: {jam['delay_percentage']:.1f}% delay ({jam['traffic_level']})")
                
            except Exception as e:
                app_logger.error(f"Failed to process batch {batch_number}: {str(e)}")
                continue
        
        # Update Roads table with latest monitoring timestamp
        update_time = datetime.now()
        for road in roads:
            road.updated_at = update_time
            session.add(road)
        
        session.commit()
        
        # Log final statistics
        success_rate = (total_processed / len(roads_list) * 100) if roads_list else 0
        jam_rate = (total_jams / total_processed * 100) if total_processed > 0 else 0
        
        app_logger.info(f"✅ Traffic monitoring completed successfully!")
        app_logger.info(f"📊 Final Statistics:")
        app_logger.info(f"  • Total roads: {len(roads_list)}")
        app_logger.info(f"  • Successfully processed: {total_processed}")
        app_logger.info(f"  • Success rate: {success_rate:.1f}%")
        app_logger.info(f"  • Traffic jams detected: {total_jams}")
        app_logger.info(f"  • Jam rate: {jam_rate:.1f}%")
        app_logger.info(f"  • Total API calls used: {total_api_calls}")
        
    except Exception as e:
        app_logger.error(f"❌ Traffic monitoring failed: {str(e)}")
        
    finally:
        if 'session' in locals():
            session.close()

    
# ================================================================
# ANPR ALERT PROCESSING BACKGROUND TASKS
# ================================================================

async def process_new_anpr_detections():
    """
    Background task to process new ANPR detections for alert generation.
    
    This task:
    1. Finds unprocessed ANPR data records (using efficient batching)
    2. Processes them through the alert system
    3. Generates alerts based on configured rules
    4. Runs every 30 seconds for near real-time processing
    
    Enhanced with parameter limit protection to prevent PostgreSQL errors.
    """
    start_time = datetime.now()
    app_logger.info("Starting ANPR alert processing for new detections")
    
    try:
        from app.services.alert_processor import alert_processor
        from app.models.models import ANPRAlert
        
        pg_session = Session(engine)
        
        # Check if ANPRAlert table exists by trying a simple query
        try:
            pg_session.exec(select(ANPRAlert).limit(1)).first()
        except Exception as table_error:
            if "does not exist" in str(table_error):
                app_logger.warning("❌ ANPRAlert table does not exist. Please run 'alembic upgrade head' to create it.")
                return
            else:
                raise table_error
        
        # CRITICAL FIX: Use efficient batching instead of large notin_ query
        # Get recent ANPR data (last 24 hours) in batches
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        # Step 1: Get total count to decide processing strategy
        total_anpr_count = pg_session.exec(
            select(func.count()).select_from(ANPRData)
            .where(ANPRData.created_at >= cutoff_time)
        ).one()
        
        app_logger.info(f"Found {total_anpr_count} ANPR records in last 24 hours to check for alerts")
        
        if total_anpr_count == 0:
            app_logger.debug("No ANPR data found in last 24 hours")
            return
        
        # Step 2: Use efficient pagination instead of large IN/NOT IN queries
        batch_size = 500  # Safe batch size
        offset = 0
        total_processed = 0
        total_alerts_generated = 0
        
        while offset < total_anpr_count:
            # Get batch of ANPR records
            anpr_batch = pg_session.exec(
                select(ANPRData)
                .where(ANPRData.created_at >= cutoff_time)
                .order_by(ANPRData.created_at.desc())
                .offset(offset)
                .limit(batch_size)
            ).all()
            
            if not anpr_batch:
                break
            
            # For each record in batch, check if it already has alerts
            unprocessed_detections = []
            batch_ids = [anpr.id for anpr in anpr_batch]
            
            # Check which IDs already have alerts (using safe batch size)
            existing_alerts = pg_session.exec(
                select(ANPRAlert.anpr_data_id)
                .where(ANPRAlert.anpr_data_id.in_(batch_ids))
            ).all()
            existing_ids_set = set(existing_alerts)
            
            # Filter to unprocessed records
            for anpr in anpr_batch:
                if anpr.id not in existing_ids_set:
                    unprocessed_detections.append(anpr)
            
            app_logger.debug(
                f"Batch {offset//batch_size + 1}: {len(unprocessed_detections)} "
                f"unprocessed out of {len(anpr_batch)} records"
            )
            
            # Process unprocessed detections in this batch
            for anpr_data in unprocessed_detections:
                try:
                    # Process the detection through alert system
                    generated_alerts = await alert_processor.process_anpr_detection(anpr_data)
                    
                    total_processed += 1
                    total_alerts_generated += len(generated_alerts)
                    
                    if generated_alerts:
                        app_logger.info(f"Generated {len(generated_alerts)} alerts for ANPR detection {anpr_data.id}")
                    
                except Exception as e:
                    app_logger.error(f"Error processing ANPR detection {anpr_data.id}: {str(e)}")
                    continue
            
            offset += batch_size
            
            # Break if we've processed enough for this run (prevent long-running tasks)
            if total_processed >= 1000:
                app_logger.info(f"Processed {total_processed} records, pausing to prevent long-running task")
                break
        
        # Log processing results with optimized batch logging
        execution_time = datetime.now() - start_time
        
        # Enhanced production metrics
        if total_processed > 0:
            alert_rate = (total_alerts_generated / total_processed) * 100
            processing_rate = total_processed / execution_time.total_seconds()
            
            app_logger.info(f"✅ ANPR alert processing completed!")
            app_logger.info(f"📊 Production Metrics:")
            app_logger.info(f"   • Detections processed: {total_processed}")
            app_logger.info(f"   • Alerts generated: {total_alerts_generated}")
            app_logger.info(f"   • Alert rate: {alert_rate:.1f}%")
            app_logger.info(f"   • Processing rate: {processing_rate:.1f} detections/sec")
            app_logger.info(f"   • Execution time: {execution_time.total_seconds():.2f}s")
            
            # Performance warnings for Arabic TMS optimization
            if processing_rate < 10:
                app_logger.warning(f"⚠️ Low processing rate detected: {processing_rate:.1f} det/sec")
            if alert_rate > 50:
                app_logger.warning(f"⚠️ High alert rate detected: {alert_rate:.1f}% - review rules")
        else:
            app_logger.debug("No new ANPR detections to process for alerts")
        
    except Exception as e:
        app_logger.error(f"❌ Error in ANPR alert processing: {str(e)}")
        if 'pg_session' in locals():
            pg_session.rollback()
    finally:
        if 'pg_session' in locals():
            pg_session.close()


def process_new_anpr_detections_sync():
    """
    Synchronous wrapper for the async process_new_anpr_detections function.
    This wrapper is needed for APScheduler compatibility since it doesn't handle async functions directly.
    """
    try:
        # Run the async function in the event loop
        asyncio.run(process_new_anpr_detections())
    except Exception as e:
        app_logger.error(f"❌ Error in sync wrapper for ANPR alert processing: {str(e)}")


def cleanup_old_alerts():
    """
    Background task to clean up old alerts and maintain database performance.
    
    This task:
    1. Archives alerts older than 90 days
    2. Removes processed alerts older than 30 days
    3. Updates alert statistics
    4. Runs daily at 2:00 AM
    """
    start_time = datetime.now()
    app_logger.info("Starting alert cleanup and archival process")
    
    try:
        from app.models.models import ANPRAlert
        
        pg_session = Session(engine)
        
        # Check if ANPRAlert table exists by trying a simple query
        try:
            pg_session.exec(select(ANPRAlert).limit(1)).first()
        except Exception as table_error:
            if "does not exist" in str(table_error):
                app_logger.warning("❌ ANPRAlert table does not exist. Please run 'alembic upgrade head' to create it.")
                return
            else:
                raise table_error
        
        # Define cleanup periods
        archive_cutoff = datetime.now() - timedelta(days=90)  # Archive after 90 days
        delete_cutoff = datetime.now() - timedelta(days=30)   # Delete acknowledged after 30 days
        
        # Count alerts before cleanup
        total_alerts_before = pg_session.exec(
            select(ANPRAlert).where(True)
        ).all()
        total_count_before = len(total_alerts_before)
        
        # Archive old unacknowledged alerts (keep but mark as archived)
        old_unacknowledged = pg_session.exec(
            select(ANPRAlert).where(
                and_(
                    ANPRAlert.created_at < archive_cutoff,
                    ANPRAlert.is_acknowledged == False
                )
            )
        ).all()
        
        archived_count = 0
        for alert in old_unacknowledged:
            # Add archived flag to metadata if it doesn't exist
            if not alert.vehicle_metadata:
                alert.vehicle_metadata = {}
            alert.vehicle_metadata['archived'] = True
            alert.vehicle_metadata['archived_at'] = datetime.now().isoformat()
            archived_count += 1
        
        # Delete old acknowledged alerts to save space
        old_acknowledged = pg_session.exec(
            select(ANPRAlert).where(
                and_(
                    ANPRAlert.created_at < delete_cutoff,
                    ANPRAlert.is_acknowledged == True
                )
            )
        ).all()
        
        deleted_count = 0
        for alert in old_acknowledged:
            pg_session.delete(alert)
            deleted_count += 1
        
        # Commit changes
        pg_session.commit()
        
        # Log cleanup results
        execution_time = datetime.now() - start_time
        app_logger.info(f"✅ Alert cleanup completed!")
        app_logger.info(f"📊 Cleanup metrics:")
        app_logger.info(f"   • Total alerts before: {total_count_before}")
        app_logger.info(f"   • Alerts archived: {archived_count}")
        app_logger.info(f"   • Alerts deleted: {deleted_count}")
        app_logger.info(f"   • Execution time: {execution_time.total_seconds():.2f} seconds")
        
    except Exception as e:
        app_logger.error(f"❌ Error in alert cleanup: {str(e)}")
        if 'pg_session' in locals():
            pg_session.rollback()
    finally:
        if 'pg_session' in locals():
            pg_session.close()


def generate_alert_statistics():
    """
    Background task to generate and cache alert statistics for dashboard.
    
    This task:
    1. Calculates daily/weekly/monthly alert statistics
    2. Updates performance metrics
    3. Generates trend analysis
    4. Runs every hour during business hours
    """
    start_time = datetime.now()
    app_logger.info("Starting alert statistics generation")
    
    try:
        from app.models.models import ANPRAlert, AlertRule, Vehicles
        
        pg_session = Session(engine)
        
        # Check if ANPRAlert table exists by trying a simple query
        try:
            pg_session.exec(select(ANPRAlert).limit(1)).first()
        except Exception as table_error:
            if "does not exist" in str(table_error):
                app_logger.warning("❌ ANPRAlert table does not exist. Please run 'alembic upgrade head' to create it.")
                return {}
            else:
                raise table_error
        
        # Define time periods for statistics
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=7)
        month_start = today_start - timedelta(days=30)
        
        # Calculate basic alert statistics
        stats = {}
        
        # Today's alerts
        today_alerts = pg_session.exec(
            select(ANPRAlert).where(ANPRAlert.created_at >= today_start)
        ).all()
        stats['total_alerts_today'] = len(today_alerts)
        
        # Unacknowledged alerts
        unacknowledged = pg_session.exec(
            select(ANPRAlert).where(ANPRAlert.is_acknowledged == False)
        ).all()
        stats['unacknowledged_alerts'] = len(unacknowledged)
        
        # Critical alerts
        critical_alerts = pg_session.exec(
            select(ANPRAlert).where(
                and_(
                    ANPRAlert.alert_priority == "critical",
                    ANPRAlert.is_acknowledged == False
                )
            )
        ).all()
        stats['critical_alerts'] = len(critical_alerts)
        
        # Alerts by priority (last 7 days)
        week_alerts = pg_session.exec(
            select(ANPRAlert).where(ANPRAlert.created_at >= week_start)
        ).all()
        
        priority_counts = {}
        for alert in week_alerts:
            priority = alert.alert_priority.value if alert.alert_priority else 'unknown'
            priority_counts[priority] = priority_counts.get(priority, 0) + 1
        stats['alerts_by_priority'] = priority_counts
        
        # Alerts by camera (last 7 days)
        camera_counts = {}
        for alert in week_alerts:
            camera = alert.camera_number
            camera_counts[camera] = camera_counts.get(camera, 0) + 1
        stats['alerts_by_camera'] = camera_counts
        
        # Response time calculation (for acknowledged alerts)
        acknowledged_alerts = [a for a in week_alerts if a.is_acknowledged and a.acknowledged_at]
        if acknowledged_alerts:
            response_times = []
            for alert in acknowledged_alerts:
                if alert.acknowledged_at and alert.created_at:
                    response_time = (alert.acknowledged_at - alert.created_at).total_seconds() / 60  # minutes
                    response_times.append(response_time)
            
            stats['response_time_avg'] = sum(response_times) / len(response_times) if response_times else 0
            stats['acknowledgment_rate'] = len(acknowledged_alerts) / len(week_alerts) if week_alerts else 0
        else:
            stats['response_time_avg'] = 0
            stats['acknowledgment_rate'] = 0
        
        # Alerts in the last hour
        hour_ago = now - timedelta(hours=1)
        recent_alerts = pg_session.exec(
            select(ANPRAlert).where(ANPRAlert.created_at >= hour_ago)
        ).all()
        stats['alerts_last_hour'] = len(recent_alerts)
        
        # Top cameras by alert volume
        top_cameras = sorted(camera_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        stats['top_cameras'] = [{'camera_number': cam, 'alert_count': count} for cam, count in top_cameras]
        
        # Store statistics in a cache file or database table
        # For now, just log the statistics
        app_logger.info(f"📊 Generated alert statistics:")
        app_logger.info(f"   • Today's alerts: {stats['total_alerts_today']}")
        app_logger.info(f"   • Unacknowledged: {stats['unacknowledged_alerts']}")
        app_logger.info(f"   • Critical alerts: {stats['critical_alerts']}")
        app_logger.info(f"   • Last hour: {stats['alerts_last_hour']}")
        app_logger.info(f"   • Avg response time: {stats['response_time_avg']:.1f} minutes")
        app_logger.info(f"   • Acknowledgment rate: {stats['acknowledgment_rate']:.1%}")
        
        execution_time = datetime.now() - start_time
        app_logger.info(f"✅ Alert statistics generated in {execution_time.total_seconds():.2f} seconds")
        
        return stats
        
    except Exception as e:
        app_logger.error(f"❌ Error generating alert statistics: {str(e)}")
        return {}
    finally:
        if 'pg_session' in locals():
            pg_session.close()

    