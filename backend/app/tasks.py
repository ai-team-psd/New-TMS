# app/tasks.py
import asyncio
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
    GoogleMapsAPIUsage,
    HistoryRoads,
    Roads,
    TrafficLevel,
    TrafficMonitoring,
    TrafficMonitoringSession,
    TrafficMonitoringStatus,
)
from app.new_api_request import SAMPLE_AMMAN_ROADS, traffic_monitor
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


# Traffic Monitoring System Functions

def monitor_amman_traffic():
    """
    Monitor traffic conditions for roads in Amman using Google Maps Routes API.
    This function runs every 10 minutes between 7:00 AM and 9:00 PM.
    Uses efficient API strategies to stay within free tier limits (5,000 calls/month).
    """
    current_hour = datetime.now().hour
    
    # Only monitor traffic between 7:00 AM and 9:00 PM
    if not (7 <= current_hour <= 21):
        app_logger.info("Traffic monitoring skipped - outside monitoring hours (7 AM - 9 PM)")
        return
    
    app_logger.info("Starting traffic monitoring for Amman roads")
    session = Session(engine)
    
    try:
        # Step 1: Get roads from database or use sample roads
        db_roads = session.exec(select(Roads)).all()
        
        if db_roads and len(db_roads) >= 10:
            # Use roads from database, but validate coordinates first
            roads_list = []
            for road in db_roads:
                # Validate coordinate format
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
                                "road_id": str(road.id)
                            })
                    except (ValueError, IndexError) as e:
                        app_logger.warning(f"Skipping road '{road.road_name}' with invalid coordinates: start='{road.start_location}', end='{road.end_location}' - {str(e)}")
                        continue
                else:
                    app_logger.warning(f"Skipping road '{road.road_name}' with missing or invalid coordinate format: start='{road.start_location}', end='{road.end_location}'")
            
            if len(roads_list) >= 10:
                app_logger.info(f"Using {len(roads_list)} valid roads from database")
            else:
                app_logger.warning(f"Only {len(roads_list)} valid roads found in database, using sample roads instead")
                roads_list = SAMPLE_AMMAN_ROADS.copy()
        else:
            # Use sample roads
            roads_list = SAMPLE_AMMAN_ROADS.copy()
            app_logger.info(f"Using {len(roads_list)} sample roads")
        
        # Limit to 30 roads as specified in requirements
        if len(roads_list) > 30:
            roads_list = roads_list[:30]
            app_logger.info(f"Limited to first 30 roads for monitoring")
        
        # Step 2: Call the traffic monitoring API
        traffic_results = asyncio.run(traffic_monitor.monitor_30_roads_efficiently(roads_list))
        
        # Step 3: Create monitoring session record
        try:
            session_create = TrafficMonitoringSession(
                total_roads_monitored=traffic_results["total_roads"],
                jammed_roads_count=traffic_results["jammed_roads"],
                api_calls_used=traffic_results["api_calls_used"],
                processing_strategy=traffic_results["processing_strategy"],
                traffic_summary=traffic_results["traffic_summary"],
                efficiency_metrics=traffic_results["efficiency_metrics"],
                worst_jams=traffic_results["worst_jams"],
                status=TrafficMonitoringStatus.active,
                execution_time_seconds=traffic_results["execution_time_seconds"],
                session_start=datetime.fromisoformat(traffic_results["timestamp"].replace('Z', '+00:00')),
                session_end=datetime.now()
            )
            
            session.add(session_create)
            session.commit()
            session.refresh(session_create)
        except Exception as db_error:
            session.rollback()
            app_logger.error(f"Failed to create traffic monitoring session: {str(db_error)}")
            raise
        
        app_logger.info(f"Created traffic monitoring session: {session_create.id}")
        
        # Step 4: Store individual road traffic data
        successful_saves = 0
        failed_saves = 0
        
        for road_analysis in traffic_results["roads_analysis"]:
            try:
                # Find corresponding road in database
                corresponding_road = None
                if "road_id" in road_analysis and road_analysis["road_id"]:
                    corresponding_road = session.exec(
                        select(Roads).where(Roads.id == road_analysis["road_id"])
                    ).first()
                else:
                    # Try to match by name
                    corresponding_road = session.exec(
                        select(Roads).where(Roads.road_name == road_analysis["road_name"])
                    ).first()
                
                # Convert traffic level string to enum member
                traffic_level_str = road_analysis["traffic_level"]
                traffic_level_mapping = {
                    "SMOOTH": TrafficLevel.SMOOTH,
                    "LIGHT": TrafficLevel.LIGHT,
                    "MODERATE": TrafficLevel.MODERATE,
                    "HEAVY": TrafficLevel.HEAVY,
                    "SEVERE": TrafficLevel.SEVERE,
                    "NO_DATA": TrafficLevel.NO_DATA
                }
                traffic_level_enum = traffic_level_mapping.get(traffic_level_str, TrafficLevel.NO_DATA)
                
                # Create traffic monitoring record
                traffic_record = TrafficMonitoring(
                    road_id=corresponding_road.id if corresponding_road else None,
                    monitoring_session_id=session_create.id,
                    traffic_level=traffic_level_enum,
                    traffic_congestion_index=road_analysis["traffic_congestion_index"],
                    delay_percentage=road_analysis["delay_percentage"],
                    current_duration_minutes=road_analysis["current_duration_minutes"],
                    baseline_duration_minutes=road_analysis["baseline_duration_minutes"],
                    delay_minutes=road_analysis["delay_minutes"],
                    is_jammed=road_analysis["is_jammed"],
                    departure_time=datetime.fromisoformat(traffic_results["timestamp"].replace('Z', '+00:00')),
                    api_response_data={
                        "road_name": road_analysis["road_name"],
                        "start_location": road_analysis["start_location"],
                        "end_location": road_analysis["end_location"],
                        "api_status": road_analysis["api_status"],
                        "traffic_condition": road_analysis["traffic_condition"]
                    },
                    processing_strategy=traffic_results["processing_strategy"],
                    api_calls_used=1,  # Distributed across roads
                    confidence_score=road_analysis["confidence_score"]
                )
                
                session.add(traffic_record)
                successful_saves += 1
                
            except Exception as e:
                failed_saves += 1
                app_logger.error(f"Failed to save traffic data for road {road_analysis.get('road_name', 'Unknown')}: {str(e)}")
        
        # Commit all traffic records
        session.commit()
        
        # Step 5: Track Google Maps API usage
        try:
            api_usage = GoogleMapsAPIUsage(
                api_endpoint="directions/v2:computeRouteMatrix",
                request_count=traffic_results["api_calls_used"],
                elements_processed=traffic_results["efficiency_metrics"].get("matrix_elements_used", 0),
                cost_estimate=traffic_results["api_calls_used"] * 0.005,  # Estimated cost per call
                request_date=datetime.now(),
                success_count=successful_saves,
                error_count=failed_saves,
                response_time_avg_ms=traffic_results["execution_time_seconds"] * 1000
            )
            session.add(api_usage)
            session.commit()
        except Exception as e:
            app_logger.error(f"Failed to track API usage: {str(e)}")
        
        # Step 6: Log summary
        jammed_roads = [road for road in traffic_results["roads_analysis"] if road["is_jammed"]]
        app_logger.info(f"✅ Traffic monitoring completed successfully:")
        app_logger.info(f"   • Roads monitored: {traffic_results['total_roads']}")
        app_logger.info(f"   • Jammed roads: {traffic_results['jammed_roads']}")
        app_logger.info(f"   • API calls used: {traffic_results['api_calls_used']}")
        app_logger.info(f"   • Processing strategy: {traffic_results['processing_strategy']}")
        app_logger.info(f"   • Execution time: {traffic_results['execution_time_seconds']}s")
        app_logger.info(f"   • Records saved: {successful_saves}/{successful_saves + failed_saves}")
        
        if jammed_roads:
            app_logger.warning(f"🚨 Traffic jams detected on {len(jammed_roads)} roads:")
            for road in jammed_roads[:5]:  # Log top 5 jammed roads
                app_logger.warning(f"   • {road['road_name']}: {road['delay_percentage']:.1f}% delay ({road['traffic_level']})")
        
    except Exception as e:
        app_logger.error(f"❌ Traffic monitoring failed: {str(e)}")
        
        # Update session status to error if session was created
        try:
            if 'session_create' in locals():
                session.rollback()  # Rollback any pending transaction first
                session_create.status = TrafficMonitoringStatus.error
                # Truncate error message to fit database field limit (1000 chars)
                error_msg = str(e)
                session_create.error_message = error_msg[:1000] if len(error_msg) > 1000 else error_msg
                session.add(session_create)
                session.commit()
        except Exception as update_error:
            app_logger.error(f"Failed to update session error status: {str(update_error)}")
            session.rollback()
    
    finally:
        session.close()


def get_traffic_monitoring_statistics() -> dict:
    """
    Get traffic monitoring statistics for the current month.
    
    Returns:
        dict: Traffic monitoring statistics including API usage and efficiency metrics
    """
    session = Session(engine)
    
    try:
        # Current month boundaries
        now = datetime.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Get monitoring sessions for current month
        sessions = session.exec(
            select(TrafficMonitoringSession)
            .where(TrafficMonitoringSession.session_start >= month_start)
            .order_by(TrafficMonitoringSession.session_start.desc())
        ).all()
        
        # Get API usage for current month
        api_usage = session.exec(
            select(GoogleMapsAPIUsage)
            .where(GoogleMapsAPIUsage.request_date >= month_start)
        ).all()
        
        # Calculate statistics
        total_sessions = len(sessions)
        total_api_calls = sum(session.api_calls_used for session in sessions)
        total_roads_monitored = sum(session.total_roads_monitored for session in sessions)
        total_jams_detected = sum(session.jammed_roads_count for session in sessions)
        
        # Calculate average execution time
        avg_execution_time = (
            sum(session.execution_time_seconds for session in sessions if session.execution_time_seconds) 
            / total_sessions if total_sessions > 0 else 0
        )
        
        # API efficiency
        monthly_limit = 5000  # Free tier limit
        usage_percentage = (total_api_calls / monthly_limit) * 100
        
        # Traffic pattern analysis
        traffic_levels_distribution = {
            "SMOOTH": 0, "LIGHT": 0, "MODERATE": 0, "HEAVY": 0, "SEVERE": 0, "NO_DATA": 0
        }
        
        for session in sessions:
            traffic_summary = session.traffic_summary or {}
            for level, count in traffic_summary.items():
                if level in traffic_levels_distribution:
                    traffic_levels_distribution[level] += count
        
        statistics = {
            "timestamp": now.isoformat(),
            "monitoring_statistics": {
                "total_sessions": total_sessions,
                "total_roads_monitored": total_roads_monitored,
                "total_jams_detected": total_jams_detected,
                "average_execution_time_seconds": round(avg_execution_time, 2),
                "success_rate": len([s for s in sessions if s.status == TrafficMonitoringStatus.active]) / total_sessions * 100 if total_sessions > 0 else 0
            },
            "api_usage": {
                "total_calls_this_month": total_api_calls,
                "monthly_limit": monthly_limit,
                "usage_percentage": round(usage_percentage, 2),
                "remaining_calls": monthly_limit - total_api_calls,
                "estimated_daily_usage": total_api_calls / now.day if now.day > 0 else 0
            },
            "traffic_patterns": {
                "distribution": traffic_levels_distribution,
                "jam_rate": (total_jams_detected / total_roads_monitored * 100) if total_roads_monitored > 0 else 0
            },
            "latest_session": {
                "timestamp": sessions[0].session_start.isoformat() if sessions else None,
                "jammed_roads": sessions[0].jammed_roads_count if sessions else 0,
                "worst_jams": sessions[0].worst_jams if sessions else []
            }
        }
        
        return statistics
        
    except Exception as e:
        app_logger.error(f"Failed to get traffic monitoring statistics: {str(e)}")
        return {
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }
    
    finally:
        session.close()
    