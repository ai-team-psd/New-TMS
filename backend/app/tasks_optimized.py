# Optimized ANPR data processing using SQLModel engine
import concurrent.futures
import threading
import uuid
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from sqlmodel import Session, select

# Import from existing modules
from app.core.config import settings
from app.core.db import engine
from app.core.logger import app_logger
from app.models.models import ANPRData

# Optional import for pyodbc - gracefully handle missing ODBC driver
try:
    import pyodbc
    PYODBC_AVAILABLE = True
except ImportError:
    PYODBC_AVAILABLE = False
    pyodbc = None


def update_anpr_data_optimized():
    """
    High-performance ANPR data update using SQLModel engine with multi-threading.
    Optimized for large datasets with reduced memory usage and faster processing.
    
    Best Practices Applied:
    1. SQLModel bulk operations with existing engine
    2. Multi-threaded batch processing
    3. Memory-efficient streaming
    4. Optimized batch sizes
    5. Comprehensive error handling and statistics
    """
    # Configuration optimized for 20-core Xeon Silver 4210 CPU
    FETCH_BATCH_SIZE = 3000  # Increased for powerful hardware
    INSERT_BATCH_SIZE = 1500  # Increased for better bulk insert performance
    MAX_WORKERS = 14  # Set to 14 concurrent threads as requested
    
    app_logger.info("🚀 Starting optimized ANPR data update from MSSQL")
    app_logger.info(f"⚙️ Configuration: {FETCH_BATCH_SIZE} fetch size, {INSERT_BATCH_SIZE} insert size, {MAX_WORKERS} workers")
    
    if not PYODBC_AVAILABLE:
        app_logger.warning("❌ ANPR data update skipped: pyodbc not available (ODBC driver not installed)")
        return
    
    mssql_conn = None
    stats = {
        'total_fetched': 0,
        'total_inserted': 0,
        'batches_processed': 0,
        'duplicates_skipped': 0,
        'start_time': datetime.now()
    }
    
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
        
        # Get the latest read_id from PostgreSQL using existing engine
        with Session(engine) as session:
            latest_record = session.exec(
                select(ANPRData)
                .order_by(ANPRData.read_id.desc())
                .limit(1)
            ).first()
            last_read_id = latest_record.read_id if latest_record else 0
        
        app_logger.info(f"Last processed ReadingID: {last_read_id}")
        
        # Query MSSQL for new records
        mssql_query = """
        SELECT ReadingID, Plate, Date, Time, CameraID
        FROM [dbo].[Vw_ReadingData2]
        WHERE ReadingID > ?
        ORDER BY ReadingID ASC
        """
        
        app_logger.info(f"Fetching MSSQL records with ReadingID > {last_read_id}")
        mssql_cursor.execute(mssql_query, (last_read_id,))
        
        def process_batch_with_sqlmodel(batch_data):
            """Process a batch using SQLModel engine with optimized bulk operations."""
            if not batch_data:
                return {'inserted': 0, 'skipped': 0}
            
            thread_id = threading.current_thread().ident
            thread_name = threading.current_thread().name
            batch_start_time = datetime.now()
            app_logger.info(f"🔄 {thread_name}: Starting batch processing of {len(batch_data)} records")
            
            # Transform MSSQL data to ANPRData objects
            anpr_records = []
            skipped_count = 0
            
            for row in batch_data:
                reading_id, plate, date_part, time_part, camera_id = row
                
                # Process datetime
                if date_part and time_part:
                    created_at = datetime.combine(date_part, time_part)
                elif date_part:
                    created_at = datetime.combine(date_part, datetime.min.time())
                else:
                    created_at = datetime.now()
                
                # Handle null values
                plate_number = plate.strip() if plate else ""
                cam_number = camera_id if camera_id is not None else 0
                updated_at = datetime.now()
                
                # Create ANPRData record
                anpr_record = ANPRData(
                    read_id=reading_id,
                    cam_number=cam_number,
                    plate_number=plate_number,
                    created_at=created_at,
                    updated_at=updated_at
                )
                anpr_records.append(anpr_record)
            
            # Use SQLModel engine for bulk insert with duplicate handling
            inserted_count = 0
            try:
                with Session(engine) as session:
                    app_logger.debug(f"{thread_name}: Checking for existing read_ids in batch")
                    
                    # Check for existing read_ids in this batch to avoid duplicates
                    read_ids = [record.read_id for record in anpr_records]
                    existing_read_ids = set()
                    
                    if read_ids:
                        # Use DISTINCT to get unique read_ids that already exist
                        existing_records = session.exec(
                            select(ANPRData.read_id).where(ANPRData.read_id.in_(read_ids)).distinct()
                        ).all()
                        existing_read_ids = set(existing_records)
                        app_logger.debug(f"{thread_name}: Found {len(existing_read_ids)} existing records out of {len(read_ids)} in batch")
                    
                    # Filter out duplicates - only keep records with read_ids not in database
                    new_records = []
                    seen_in_batch = set()  # Track duplicates within the current batch
                    
                    for record in anpr_records:
                        # Skip if already exists in database or already processed in this batch
                        if record.read_id not in existing_read_ids and record.read_id not in seen_in_batch:
                            new_records.append(record)
                            seen_in_batch.add(record.read_id)
                    
                    skipped_count = len(anpr_records) - len(new_records)
                    
                    if new_records:
                        # Bulk insert using add_all for efficiency
                        try:
                            session.add_all(new_records)
                            session.commit()
                            inserted_count = len(new_records)
                            
                            processing_time = datetime.now() - batch_start_time
                            app_logger.info(f"✅ {thread_name}: Successfully processed batch in {processing_time.total_seconds():.2f}s - "
                                          f"inserted {inserted_count}, skipped {skipped_count} duplicates")
                        except Exception as insert_error:
                            # Handle unique constraint violations gracefully
                            session.rollback()
                            app_logger.warning(f"⚠️ {thread_name}: Bulk insert failed, trying individual inserts: {insert_error}")
                            
                            # Try inserting records one by one to handle any remaining duplicates
                            for record in new_records:
                                try:
                                    session.add(record)
                                    session.commit()
                                    inserted_count += 1
                                except Exception as single_error:
                                    session.rollback()
                                    if "duplicate" in str(single_error).lower() or "unique" in str(single_error).lower():
                                        skipped_count += 1
                                        app_logger.debug(f"{thread_name}: Skipped duplicate read_id {record.read_id}")
                                    else:
                                        app_logger.error(f"❌ {thread_name}: Error inserting record {record.read_id}: {single_error}")
                            
                            processing_time = datetime.now() - batch_start_time
                            app_logger.info(f"✅ {thread_name}: Completed individual inserts in {processing_time.total_seconds():.2f}s - "
                                          f"inserted {inserted_count}, skipped {skipped_count}")
                    else:
                        processing_time = datetime.now() - batch_start_time
                        app_logger.info(f"⏭️ {thread_name}: Completed in {processing_time.total_seconds():.2f}s - "
                                      f"no new records (all {skipped_count} were duplicates)")
                        
            except Exception as e:
                processing_time = datetime.now() - batch_start_time
                app_logger.error(f"❌ {thread_name}: Error processing batch after {processing_time.total_seconds():.2f}s: {e}")
                if 'session' in locals():
                    session.rollback()
                raise
            
            return {'inserted': inserted_count, 'skipped': skipped_count}
        
        # Stream processing with batching and threading
        app_logger.info("🔄 Starting multi-threaded streaming data processing...")
        
        current_batch = []
        batch_submit_times = {}  # Track when each batch was submitted
        
        # Use ThreadPoolExecutor for concurrent processing
        with ThreadPoolExecutor(max_workers=MAX_WORKERS, thread_name_prefix="ANPRWorker") as executor:
            futures = []
            
            while True:
                # Fetch records in batches from MSSQL
                rows = mssql_cursor.fetchmany(FETCH_BATCH_SIZE)
                if not rows:
                    app_logger.info("📄 No more records to fetch from MSSQL")
                    break
                
                stats['total_fetched'] += len(rows)
                current_batch.extend(rows)
                
                app_logger.debug(f"📥 Fetched {len(rows)} records from MSSQL "
                               f"(cumulative: {stats['total_fetched']:,}, pending: {len(current_batch)})")
                
                # Process when we have enough records for a batch
                while len(current_batch) >= INSERT_BATCH_SIZE:
                    batch_to_process = current_batch[:INSERT_BATCH_SIZE]
                    current_batch = current_batch[INSERT_BATCH_SIZE:]
                    
                    # Submit batch for processing
                    future = executor.submit(process_batch_with_sqlmodel, batch_to_process)
                    futures.append(future)
                    stats['batches_processed'] += 1
                    batch_submit_times[stats['batches_processed']] = datetime.now()
                    
                    app_logger.info(f"📦 Submitted batch {stats['batches_processed']} for processing "
                                  f"(fetched: {stats['total_fetched']:,})")
                    
                    # Manage concurrent futures to prevent memory buildup
                    if len(futures) >= MAX_WORKERS * 2:  # Now 28 futures (14 * 2)
                        # Wait for oldest future to complete
                        oldest_future = futures.pop(0)
                        completed_batch_num = stats['batches_processed'] - len(futures)
                        batch_submit_time = batch_submit_times.get(completed_batch_num, datetime.now())
                        processing_duration = datetime.now() - batch_submit_time
                        
                        try:
                            result = oldest_future.result(timeout=180)  # 3 min timeout
                            stats['total_inserted'] += result['inserted']
                            stats['duplicates_skipped'] += result['skipped']
                            app_logger.info(f"✅ Batch {completed_batch_num} completed in {processing_duration.total_seconds():.1f}s: "
                                          f"{result['inserted']} inserted, {result['skipped']} skipped "
                                          f"(total so far: {stats['total_inserted']:,} inserted)")
                            
                            # Clean up timing info
                            batch_submit_times.pop(completed_batch_num, None)
                        except concurrent.futures.TimeoutError:
                            app_logger.error(f"⏰ Batch {completed_batch_num} timed out after 3 minutes")
                        except Exception as e:
                            app_logger.error(f"❌ Batch {completed_batch_num} processing failed: {e}")
            
            # Process remaining records
            if current_batch:
                future = executor.submit(process_batch_with_sqlmodel, current_batch)
                futures.append(future)
                stats['batches_processed'] += 1
                app_logger.info(f"📦 Submitted final batch {stats['batches_processed']} for processing "
                              f"({len(current_batch)} records)")
            
            # Wait for all futures to complete
            app_logger.info(f"⏳ Waiting for {len(futures)} remaining batches to complete...")
            completed_batches = 0
            for i, future in enumerate(futures, 1):
                try:
                    result = future.result(timeout=180)  # 3 min timeout per batch
                    stats['total_inserted'] += result['inserted']
                    stats['duplicates_skipped'] += result['skipped']
                    completed_batches += 1
                    
                    if i % 5 == 0 or i == len(futures):  # Log every 5th batch or the last one
                        app_logger.info(f"📊 Progress: {completed_batches}/{len(futures)} batches completed "
                                      f"(running total: {stats['total_inserted']:,} inserted)")
                except concurrent.futures.TimeoutError:
                    app_logger.error(f"⏰ Batch {i}/{len(futures)} timed out after 3 minutes")
                except Exception as e:
                    app_logger.error(f"❌ Batch {i}/{len(futures)} processing failed: {e}")
        
        # Final statistics
        duration = datetime.now() - stats['start_time']
        records_per_second = stats['total_inserted'] / duration.total_seconds() if duration.total_seconds() > 0 else 0
        
        app_logger.info(f"✅ Optimized ANPR data update completed successfully!")
        app_logger.info(f"📊 Performance Statistics:")
        app_logger.info(f"  • Total records fetched: {stats['total_fetched']:,}")
        app_logger.info(f"  • Total records inserted: {stats['total_inserted']:,}")
        app_logger.info(f"  • Duplicates skipped: {stats['duplicates_skipped']:,}")
        app_logger.info(f"  • Batches processed: {stats['batches_processed']}")
        app_logger.info(f"  • Processing time: {duration}")
        app_logger.info(f"  • Insertion rate: {records_per_second:.1f} records/second")
        app_logger.info(f"  • Batch size: {INSERT_BATCH_SIZE:,} records per batch")
        app_logger.info(f"  • Worker threads: {MAX_WORKERS}")
        
        # Log efficiency metrics
        if stats['total_fetched'] > 0:
            duplicate_rate = (stats['duplicates_skipped'] / stats['total_fetched']) * 100
            app_logger.info(f"  • Duplicate rate: {duplicate_rate:.1f}%")
            
            if stats['batches_processed'] > 0:
                avg_batch_time = duration.total_seconds() / stats['batches_processed']
                app_logger.info(f"  • Avg batch processing time: {avg_batch_time:.2f} seconds")
        
        return {
            'total_fetched': stats['total_fetched'],
            'total_inserted': stats['total_inserted'],
            'duplicates_skipped': stats['duplicates_skipped'],
            'duration_seconds': duration.total_seconds(),
            'records_per_second': records_per_second
        }
        
    except Exception as e:
        error_message = str(e)
        if PYODBC_AVAILABLE and 'pyodbc' in error_message.lower():
            app_logger.error(f"❌ MSSQL connection error: {error_message}")
        else:
            app_logger.error(f"❌ Error in optimized ANPR data update: {error_message}")
        
        # Log partial statistics if available
        if stats['total_fetched'] > 0:
            app_logger.info(f"📊 Partial completion: {stats['total_inserted']:,} of {stats['total_fetched']:,} records processed")
    
    finally:
        # Clean up connections
        if mssql_conn:
            mssql_conn.close()
            app_logger.debug("MSSQL connection closed")