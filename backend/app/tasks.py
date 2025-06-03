# app/tasks.py
from datetime import datetime, timedelta

from pymongo import MongoClient
from sqlmodel import Session, select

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
from app.core.mongo import check_mongo_connectivity, get_mongo_collections_info
from app.models.models import (
    ANPRDaily,
    ANPRData,
    ANPRHourly,
    ANPRMinutely,
    HistoryRoads,
    Roads,
)
from app.request_api import get_road_data, get_route_matrix_for_roads

# Time constraints for road updates
START_HOUR = 8  # 8:00 AM
END_HOUR = 20    # 8:00 PM


# A helper function to update road data using bulk processing
def update_road_data():
    """Fetch and update road data using bulk Google Routes API during working hours"""
    try:
        current_hour = datetime.now().hour

        # Only update roads between 8:00 AM and 8:00 PM
        if START_HOUR <= current_hour < END_HOUR:
            # Create a database session
            session = Session(engine)
            
            try:
                # Get all roads from database
                roads = session.exec(select(Roads)).all()
                
                if not roads:
                    app_logger.info("No roads found in database")
                    return
                
                app_logger.info(f"Starting bulk update for {len(roads)} roads")
                
                # Process roads in batches for optimal API usage
                batch_size = 25  # Google Routes API limit
                total_roads = len(roads)
                successful_updates = 0
                failed_updates = 0
                api_calls_made = 0
                
                for i in range(0, len(roads), batch_size):
                    batch_roads = roads[i:i + batch_size]
                    batch_number = (i // batch_size) + 1
                    total_batches = (total_roads + batch_size - 1) // batch_size
                    
                    app_logger.info(f"Processing batch {batch_number}/{total_batches} ({len(batch_roads)} roads)")
                    
                    try:
                        # Extract unique locations for this batch
                        start_locations = list(dict.fromkeys([road.start_location for road in batch_roads]))
                        end_locations = list(dict.fromkeys([road.end_location for road in batch_roads]))
                        
                        # Debug logging for API request
                        app_logger.info(f"🔍 Batch {batch_number} details:")
                        app_logger.info(f"   • Start locations: {start_locations}")
                        app_logger.info(f"   • End locations: {end_locations}")
                        app_logger.info(f"   • Unique starts: {len(start_locations)}, Unique ends: {len(end_locations)}")
                        
                        # Check if batch is too large for single API call
                        if len(start_locations) > 25 or len(end_locations) > 25:
                            # Process individually for this batch
                            app_logger.warning(f"Batch {batch_number} has too many unique locations, processing individually")
                            
                            for road in batch_roads:
                                try:
                                    app_logger.info(f"🔍 Processing individual road: {road.road_name}")
                                    app_logger.info(f"   • Start: {road.start_location}")
                                    app_logger.info(f"   • End: {road.end_location}")
                                    
                                    matrix_data = get_route_matrix_for_roads([road.start_location], [road.end_location])
                                    api_calls_made += 1
                                    
                                    if matrix_data["matrix_results"]:
                                        route_info = matrix_data["matrix_results"][0]
                                        
                                        if route_info["condition"] == "ROUTE_EXISTS":
                                            # Update road data
                                            old_duration = road.duration
                                            old_distance = road.distance
                                            
                                            if route_info["distance"]:
                                                road.distance = route_info["distance"]["text"]
                                            if route_info["duration"]:
                                                road.duration = route_info["duration"]["text"]
                                            if route_info["duration_in_traffic"]:
                                                road.duration_in_traffic = route_info["duration_in_traffic"]["text"]
                                                road.duration_in_traffic_time = str(route_info["duration_in_traffic"]["seconds"])
                                            if route_info["duration"]:
                                                road.duration_time = str(route_info["duration"]["seconds"])
                                            
                                            road.updated_at = datetime.now()
                                            
                                            # Save to database
                                            session.add(road)
                                            session.commit()
                                            session.refresh(road)
                                            
                                            # Create history record
                                            history_road = HistoryRoads(
                                                road_id=road.id,
                                                road_name=road.road_name,
                                                start_location=road.start_location,
                                                end_location=road.end_location,
                                                distance=road.distance,
                                                duration=road.duration,
                                                duration_in_traffic=road.duration_in_traffic,
                                                duration_in_traffic_time=road.duration_in_traffic_time,
                                                duration_time=road.duration_time,
                                                polyline=route_info.get("polyline", ""),
                                                traffic_conditions="Real-time",
                                                weather_conditions="Unknown",
                                                source="Google Routes API Scheduled Update",
                                                api_response=matrix_data
                                            )
                                            session.add(history_road)
                                            session.commit()
                                            
                                            successful_updates += 1
                                            app_logger.info(f"✅ Updated road {road.road_name}: {old_duration} → {road.duration}")
                                        else:
                                            failed_updates += 1
                                            app_logger.warning(f"⚠️ Road {road.road_name} API condition: {route_info['condition']}")
                                    else:
                                        failed_updates += 1
                                        app_logger.error(f"❌ No matrix results for road {road.road_name}")
                                        
                                except Exception as e:
                                    failed_updates += 1
                                    app_logger.error(f"❌ Failed to update road {road.road_name}: {str(e)}")
                                    app_logger.error(f"   • Start location: {road.start_location}")
                                    app_logger.error(f"   • End location: {road.end_location}")
                            continue
                        
                        # Process batch efficiently with single API call
                        app_logger.info(f"🚀 Making bulk API call for batch {batch_number}")
                        matrix_data = get_route_matrix_for_roads(start_locations, end_locations)
                        api_calls_made += 1
                        
                        # Create lookup for results
                        results_lookup = {}
                        for result in matrix_data["matrix_results"]:
                            key = (result["origin_address"], result["destination_address"])
                            results_lookup[key] = result
                        
                        app_logger.info(f"📊 Batch {batch_number} API response received:")
                        app_logger.info(f"   • Matrix results count: {len(matrix_data['matrix_results'])}")
                        app_logger.info(f"   • Results lookup keys: {len(results_lookup)}")
                        
                        # Update each road in the batch
                        for road in batch_roads:
                            try:
                                # Find matching result for this road
                                road_key = None
                                for key in results_lookup.keys():
                                    # Try to match by coordinates or formatted address
                                    if (road.start_location in key[0] or key[0] in road.start_location) and \
                                       (road.end_location in key[1] or key[1] in road.end_location):
                                        road_key = key
                                        break
                                
                                if not road_key:
                                    # Fallback: try exact coordinate match
                                    for result in matrix_data["matrix_results"]:
                                        if (result.get("origin_coordinates") == road.start_location and 
                                            result.get("destination_coordinates") == road.end_location):
                                            road_key = (result["origin_address"], result["destination_address"])
                                            break
                                
                                if road_key and road_key in results_lookup:
                                    route_info = results_lookup[road_key]
                                    
                                    if route_info["condition"] == "ROUTE_EXISTS":
                                        # Update road data
                                        old_duration = road.duration
                                        old_distance = road.distance
                                        
                                        if route_info["distance"]:
                                            road.distance = route_info["distance"]["text"]
                                        if route_info["duration"]:
                                            road.duration = route_info["duration"]["text"]
                                        if route_info["duration_in_traffic"]:
                                            road.duration_in_traffic = route_info["duration_in_traffic"]["text"]
                                            road.duration_in_traffic_time = str(route_info["duration_in_traffic"]["seconds"])
                                        if route_info["duration"]:
                                            road.duration_time = str(route_info["duration"]["seconds"])
                                        
                                        road.updated_at = datetime.now()
                                        
                                        # Save to database
                                        session.add(road)
                                        session.commit()
                                        session.refresh(road)
                                        
                                        # Create history record
                                        history_road = HistoryRoads(
                                            road_id=road.id,
                                            road_name=road.road_name,
                                            start_location=road.start_location,
                                            end_location=road.end_location,
                                            distance=road.distance,
                                            duration=road.duration,
                                            duration_in_traffic=road.duration_in_traffic,
                                            duration_in_traffic_time=road.duration_in_traffic_time,
                                            duration_time=road.duration_time,
                                            polyline=road.polyline,
                                            traffic_conditions="Real-time",
                                            weather_conditions="Unknown",
                                            source="Google Routes API Scheduled Update",
                                            api_response=matrix_data
                                        )
                                        session.add(history_road)
                                        session.commit()
                                        
                                        successful_updates += 1
                                        app_logger.info(f"✅ Updated road {road.road_name}: {old_duration} → {road.duration}")
                                    else:
                                        failed_updates += 1
                                        app_logger.warning(f"⚠️ Road {road.road_name} API condition: {route_info['condition']}")
                                else:
                                    failed_updates += 1
                                    app_logger.error(f"❌ No matching result found for road {road.road_name}")
                                    app_logger.error(f"   • Road start: {road.start_location}")
                                    app_logger.error(f"   • Road end: {road.end_location}")
                                    app_logger.error(f"   • Available keys: {list(results_lookup.keys())}")
                                    
                            except Exception as e:
                                failed_updates += 1
                                app_logger.error(f"❌ Failed to update road {road.road_name}: {str(e)}")
                        
                        app_logger.info(f"Batch {batch_number} completed: {len(batch_roads)} roads processed")
                        
                    except Exception as batch_error:
                        app_logger.error(f"❌ Batch {batch_number} failed: {str(batch_error)}")
                        app_logger.error(f"   • Batch roads count: {len(batch_roads)}")
                        app_logger.error(f"   • Start locations: {[road.start_location for road in batch_roads]}")
                        app_logger.error(f"   • End locations: {[road.end_location for road in batch_roads]}")
                        failed_updates += len(batch_roads)
                
                # Calculate and log final statistics
                success_rate = (successful_updates / total_roads * 100) if total_roads > 0 else 0
                api_efficiency = total_roads / api_calls_made if api_calls_made > 0 else 0
                
                app_logger.info(f"🎉 Bulk road update completed!")
                app_logger.info(f"📊 Statistics:")
                app_logger.info(f"   • Total roads: {total_roads}")
                app_logger.info(f"   • Successful updates: {successful_updates}")
                app_logger.info(f"   • Failed updates: {failed_updates}")
                app_logger.info(f"   • Success rate: {success_rate:.1f}%")
                app_logger.info(f"   • API calls made: {api_calls_made}")
                app_logger.info(f"   • API efficiency: {api_efficiency:.1f} roads/call")
                
            except Exception as e:
                app_logger.error(f"❌ Database operation failed: {str(e)}")
            finally:
                session.close()
                
        else:
            app_logger.info("Road updates skipped - outside working hours (8 AM - 8 PM)")
            
    except Exception as e:
        app_logger.error(f"❌ Failed to update roads: {str(e)}")


# A helper function to perform the count given a time delta and interval label
def _count_and_store(delta: timedelta, interval_label: str):
    now = datetime.now()
    cutoff_time = now - delta

    # Connect to MongoDB
    client = MongoClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB]
    print(cutoff_time)
    # Prepare a new database session for PostgreSQL
    session = Session(engine)
    if interval_label == "minute":
        now = datetime.now() - timedelta(minutes=3)
        cutoff_time = datetime.now() - timedelta(minutes=2)
        try:
            # Result variable for tracking
            result = None
            # Loop through each collection in the MongoDB database
            for coll_name in db.list_collection_names():
                try:
                    # Try to convert collection name to integer (cam_number)
                    cam_number = int(coll_name)
                    
                    # Count documents with date in the last delta (time window)
                    count = db[coll_name].count_documents(
                        {
                            "date": {
                                "$gte": now, 
                                "$lte": cutoff_time
                            }
                        }
                    )
                    # Create a record and add it to the session
                    result = ANPRMinutely(
                        cam_number=cam_number,
                        count=count,
                        created_at=now,
                        updated_at=now
                    )
                    session.add(result)
                except ValueError as e:
                    app_logger.error(f"❌ Collection {coll_name} generated an exception: {e}")
                    # Skip collections with names that can't be converted to integers
                    app_logger.info(f"❌ Collection {coll_name} is not a valid integer")
                    continue
            # Commit changes to the database
            app_logger.info(f"🏁 Collection {coll_name} completed with {count} records processed for time window {now} to {cutoff_time} for minute counting")
            session.commit()
            # Only refresh if we have a result
            if result:
                session.refresh(result)
        finally:
            client.close()
            session.close()

    elif interval_label == "hour":
        db_hour = cutoff_time.replace(minute=0, second=0, microsecond=0)
        try:
            # Result variable for tracking
            result = None
            # Loop through each collection in the MongoDB database
            for coll_name in db.list_collection_names():
                try:
                    # Try to convert collection name to integer (cam_number)
                    cam_number = int(coll_name)
                    
                    # Count documents with created_at in the last delta (time window)
                    count = db[coll_name].count_documents(
                        {
                            "date": {
                                "$gte": cutoff_time, 
                            }
                        }
                    )
                    # Create a record and add it to the session
                    db_exists_hour = session.exec(select(ANPRHourly).where(ANPRHourly.cam_number == cam_number, ANPRHourly.created_at == db_hour)).first()
                    if db_exists_hour:
                        db_exists_hour.count = count
                        db_exists_hour.updated_at = cutoff_time
                        session.add(db_exists_hour)
                    else:
                        result = ANPRHourly(
                            cam_number=cam_number,
                            count=count,
                            created_at=db_hour,
                            updated_at=db_hour
                        )
                        session.add(result)
                except ValueError:
                    # Skip collections with names that can't be converted to integers
                    app_logger.info(f"❌ Collection {coll_name} is not a valid integer")
                    continue
            # Commit changes to the database
            session.commit()
            app_logger.info(f"🏁 Collection {coll_name} completed with {count} records processed for time window {cutoff_time} to {cutoff_time + timedelta(hours=1)} for hourly counting")
            # Only refresh if we have a result
            if result:
                session.refresh(result)
        finally:
            client.close()
            session.close()
    elif interval_label == "day":
        db_day = cutoff_time.replace(hour=0, minute=0, second=0, microsecond=0)
        try:
            # Result variable for tracking
            result = None
            # Loop through each collection in the MongoDB database
            for coll_name in db.list_collection_names():
                try:
                    # Try to convert collection name to integer (cam_number)
                    cam_number = int(coll_name)
                    
                    # Count documents with created_at in the last delta (time window)
                    count = db[coll_name].count_documents(
                        {
                            "date": {
                                "$gte": cutoff_time, 
                            }
                        }
                    )
                    app_logger.info(f"🏁 Collection {coll_name} completed with {count} records processed for time window {cutoff_time} to {cutoff_time + timedelta(hours=24)}")
                    # Create a record and add it to the session
                    db_exists_day = session.exec(select(ANPRDaily).where(ANPRDaily.cam_number == cam_number, ANPRDaily.created_at == db_day)).first()
                    if db_exists_day:
                        db_exists_day.count = count
                        db_exists_day.updated_at = cutoff_time
                        session.add(db_exists_day)
                    else:
                        result = ANPRDaily(
                            cam_number=cam_number,
                            count=count,
                            created_at=db_day,
                            updated_at=db_day
                        )
                        session.add(result)
                    app_logger.info(f"🏁 Collection {coll_name} added to session")
                except ValueError:
                    # Skip collections with names that can't be converted to integers
                    app_logger.info(f"❌ Collection {coll_name} is not a valid integer")
                    continue
            # Commit changes to the database
            session.commit()
            # Only refresh if we have a result
            if result:
                session.refresh(result)
        finally:
            client.close()
            session.close()


# MongoDB Sync Task
def sync_anpr_minutely_data(lookback_hours: int = 1, batch_size: int = 100) -> dict:
    """
    Synchronize ANPR minutely data from MongoDB to PostgreSQL.
    
    Args:
        lookback_hours: How many hours to look back for new data
        batch_size: Number of records to process in each batch
        
    Returns:
        dict: Sync statistics and status
    """
    sync_stats = {
        "status": "failed",
        "start_time": datetime.now(),
        "end_time": None,
        "total_records_processed": 0,
        "cameras_processed": 0,
        "errors": [],
        "mongodb_connected": False,
        "last_sync_time": None
    }
    
    try:
        app_logger.info(f"Starting ANPR minutely data sync (lookback: {lookback_hours} hours)")
        
        # Check MongoDB connectivity first
        is_connected, connection_msg = check_mongo_connectivity()
        sync_stats["mongodb_connected"] = is_connected
        
        if not is_connected:
            error_msg = f"MongoDB connectivity check failed: {connection_msg}"
            app_logger.error(f"❌ {error_msg}")
            sync_stats["errors"].append(error_msg)
            return sync_stats
        
        # Get MongoDB collections info
        mongo_info = get_mongo_collections_info()
        if "error" in mongo_info:
            error_msg = f"Failed to get MongoDB collections info: {mongo_info['error']}"
            app_logger.error(f"❌ {error_msg}")
            sync_stats["errors"].append(error_msg)
            return sync_stats
        
        camera_collections = mongo_info["camera_collections"]
        if not camera_collections:
            app_logger.warning("No valid camera collections found in MongoDB")
            sync_stats["status"] = "no_data"
            return sync_stats
        
        app_logger.info(f"Found {len(camera_collections)} camera collections")
        
        # Create database session
        session = Session(engine)
        
        # Determine sync start time
        cutoff_time = datetime.now() - timedelta(hours=lookback_hours)
        
        # Get the last record to determine where to start
        last_record = session.exec(
            select(ANPRMinutely)
            .order_by(ANPRMinutely.created_at.desc())
            .limit(1)
        ).first()
        
        if last_record and last_record.created_at > cutoff_time:
            start_time = last_record.created_at
            app_logger.info(f"Resuming sync from last record: {start_time}")
        else:
            start_time = cutoff_time
            app_logger.info(f"Starting sync from cutoff time: {start_time}")
        
        sync_stats["last_sync_time"] = start_time
        
        # Connect to MongoDB for data processing
        client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)
        db = client[settings.MONGO_DB]
        
        # Process data in minute intervals
        current_time = start_time.replace(second=0, microsecond=0)
        now = datetime.now().replace(second=0, microsecond=0)
        total_records = 0
        
        while current_time < now:
            next_time = current_time + timedelta(minutes=1)
            
            for cam_number in camera_collections:
                try:
                    # Count documents in MongoDB for this time window
                    count = db[str(cam_number)].count_documents({
                        "date": {
                            "$gte": current_time,
                            "$lt": next_time
                        }
                    })

                    # Create new ANPRMinutely record
                    record = ANPRMinutely(
                        cam_number=cam_number,
                        count=count,
                        created_at=current_time,
                        updated_at=current_time
                    )
                    session.add(record)
                    total_records += 1
                    
                except Exception as e:
                    error_msg = f"Error processing camera {cam_number} at {current_time}: {str(e)}"
                    app_logger.error(error_msg)
                    sync_stats["errors"].append(error_msg)
                    continue

            # Commit in batches
            if total_records % batch_size == 0 and total_records > 0:
                session.commit()
                app_logger.info(f"Committed batch - processed {total_records} records up to {current_time}")

            current_time = next_time

        # Final commit
        if total_records % batch_size != 0:
            session.commit()
        
        # Close connections
        client.close()
        session.close()
        
        sync_stats.update({
            "status": "success",
            "total_records_processed": total_records,
            "cameras_processed": len(camera_collections),
            "end_time": datetime.now()
        })
        
        app_logger.info(f"✅ ANPR sync completed successfully - {total_records} records processed")
        return sync_stats
        
    except Exception as e:
        error_msg = f"Error during ANPR sync: {str(e)}"
        app_logger.error(f"❌ {error_msg}")
        sync_stats["errors"].append(error_msg)
        sync_stats["end_time"] = datetime.now()
        return sync_stats


def check_mongodb_health() -> dict:
    """
    Check MongoDB health and return detailed status.
    
    Returns:
        dict: MongoDB health status
    """
    health_status = {
        "timestamp": datetime.now(),
        "mongodb_connected": False,
        "connection_message": "",
        "collections_info": {},
        "latest_data_timestamp": None,
        "data_freshness_hours": None
    }
    
    try:
        # Check MongoDB connectivity
        is_connected, connection_msg = check_mongo_connectivity()
        health_status["mongodb_connected"] = is_connected
        health_status["connection_message"] = connection_msg
        
        if not is_connected:
            return health_status
        
        # Get collections info
        mongo_info = get_mongo_collections_info()
        health_status["collections_info"] = mongo_info
        
        # Check data freshness
        client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)
        db = client[settings.MONGO_DB]
        
        latest_timestamp = None
        for cam_number in mongo_info.get("camera_collections", []):
            try:
                latest_doc = db[str(cam_number)].find({}, {"date": 1}).sort("date", -1).limit(1)
                latest_doc = list(latest_doc)
                
                if latest_doc:
                    doc_date = latest_doc[0]["date"]
                    if latest_timestamp is None or doc_date > latest_timestamp:
                        latest_timestamp = doc_date
            except Exception as e:
                app_logger.warning(f"Error checking latest timestamp for camera {cam_number}: {str(e)}")
                continue
        
        if latest_timestamp:
            health_status["latest_data_timestamp"] = latest_timestamp
            data_age = datetime.now() - latest_timestamp
            health_status["data_freshness_hours"] = data_age.total_seconds() / 3600
        
        client.close()
        
    except Exception as e:
        app_logger.error(f"Error checking MongoDB health: {str(e)}")
        health_status["connection_message"] = f"Health check error: {str(e)}"
    
    return health_status

def update_anpr_data():
    """
    Fetch latest ANPR data from MSSQL database and insert into PostgreSQL.
    Checks for existing records by ReadingID to avoid duplicates.
    
    MSSQL Schema:
    - ReadingID (bigint, not null) - Primary key
    - Plate (varchar(20), null) - License plate number
    - Date (date, null) - Date of reading
    - Time (time(7), null) - Time of reading
    - CameraID (int, null) - Camera identifier
    """
    app_logger.info("Starting ANPR data update from MSSQL")
    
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
        
        new_records = []
        records_count = 0
        batch_size = 100
        
        while True:
            # Fetch records in batches
            rows = mssql_cursor.fetchmany(batch_size)
            if not rows:
                break
                
            for row in rows:
                reading_id, plate, date_part, time_part, camera_id = row
                
                # Check if this ReadingID already exists in PostgreSQL (extra safety check)
                existing_record = pg_session.exec(
                    select(ANPRData).where(ANPRData.read_id == reading_id)
                ).first()
                
                if existing_record:
                    app_logger.debug(f"Record with ReadingID {reading_id} already exists, skipping")
                    continue
                
                # Combine date and time into datetime if both are available
                created_at = datetime.now()  # Default fallback
                if date_part and time_part:
                    # Combine date and time into a single datetime
                    created_at = datetime.combine(date_part, time_part)
                elif date_part:
                    # Use date with midnight time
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
                records_count += 1
                
                # Insert in batches to avoid memory issues
                if len(new_records) >= batch_size:
                    pg_session.add_all(new_records)
                    pg_session.commit()
                    app_logger.info(f"Inserted batch of {len(new_records)} records")
                    new_records = []
        
        # Insert remaining records
        if new_records:
            pg_session.add_all(new_records)
            pg_session.commit()
            app_logger.info(f"Inserted final batch of {len(new_records)} records")
        
        app_logger.info(f"✅ ANPR data update completed successfully. Total new records: {records_count}")
        
    except pyodbc.Error as e:
        app_logger.error(f"❌ MSSQL connection error: {str(e)}")
        if pg_session:
            pg_session.rollback()
    except Exception as e:
        app_logger.error(f"❌ Error updating ANPR data: {str(e)}")
        if pg_session:
            pg_session.rollback()
    finally:
        # Clean up connections
        if mssql_conn:
            mssql_conn.close()
            app_logger.debug("MSSQL connection closed")
        if pg_session:
            pg_session.close()
            app_logger.debug("PostgreSQL session closed")
    