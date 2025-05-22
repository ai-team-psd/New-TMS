# app/tasks.py
from datetime import datetime, timedelta

from pymongo import MongoClient
from sqlmodel import Session, select

from app.core.config import settings
from app.core.db import engine
from app.core.logger import app_logger
from app.models.models import (
    ANPRDaily,
    ANPRHourly,
    ANPRMinutely,
    HistoryRoads,
    Roads,
)
from app.request_api import get_road_data

# Time constraints for road updates
START_HOUR = 8  # 8:00 AM
END_HOUR = 20    # 8:00 PM


# A helper function to update road data
def update_road_data():
    """Fetch and update road data from Google Maps API during working hours"""
    try:
        current_hour = datetime.now().hour

        # Only update roads between 8:00 AM and 8:00 PM
        if START_HOUR <= current_hour < END_HOUR:
            # Create a database session
            session = Session(engine)
            
            # Get all roads from database
            roads = session.exec(select(Roads)).all()
            
            for road in roads:
                try:
                    # Fetch updated road data from Google API
                    road_data = get_road_data(road.start_location, road.end_location)
                    if road_data:
                        # Update road properties
                        updated_road = road_data[0]
                        road.road_name = updated_road['legs'][0]['start_address']
                        road.distance = updated_road['legs'][0]['distance']['text']
                        road.duration = updated_road['legs'][0]['duration']['text']
                        road.duration_in_traffic = updated_road['legs'][0]['duration_in_traffic']['text']
                        road.duration_in_traffic_time = updated_road['legs'][0]['duration_in_traffic']['value']
                        road.duration_time = updated_road['legs'][0]['duration']['value']
                        road.polyline = updated_road['overview_polyline']['points']
                        road.updated_at = datetime.now()
                        
                        # Update the road in database
                        session.add(road)
                        session.commit()
                        session.refresh(road)
                        history_road = HistoryRoads(
                            road_id=road.id,
                            road_name=road.road_name,
                            start_location=road.start_location,
                            end_location=road.end_location,
                            distance=road.distance,
                            duration=road.duration,
                            duration_in_traffic=road.duration_in_traffic,
                            duration_in_traffic_time=str(road.duration_in_traffic_time),
                            duration_time=str(road.duration_time),
                            polyline=road.polyline,
                            traffic_conditions='Unknown',
                            weather_conditions='Unknown',
                            source='Google Maps',
                            api_response={},
                        )
                        session.add(history_road)
                        session.commit()
                        session.refresh(history_road)
                        app_logger.info(f"✅ Updated road {road.road_name} successfully")
                except Exception as e:
                    app_logger.error(f"❌ Failed to update road {road.road_name}: {str(e)}")
                    continue
            
            session.close()
        else:
            app_logger.info("Road updates skipped - outside working hours")
            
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