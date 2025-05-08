from sqlmodel import func, Session, create_engine, select
import json
import logging
from typing import List, Dict, Any
import os
import csv
from datetime import datetime, timedelta
import sys
from pymongo import MongoClient

from app import crud
from app.core.config import settings
from app.models.models import User, UserCreate, Vehicles, VehiclesCreate, ANPRMinutely
from app.core.logger import app_logger

engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)



def init_db(session: Session) -> None:
    # Tables should be created with Alembic migrations
    # But if you don't want to use migrations, create
    # the tables un-commenting the next lines
    # from sqlmodel import SQLModel

    # This works because the models are already imported and registered from app.models
    # SQLModel.metadata.create_all(engine)
    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = crud.create_user(session=session, user_create=user_in)
    
    vehicles = session.exec(select(func.count()).select_from(Vehicles)).one()
    if vehicles <= 0:
        logger.info("Loading vehicles data from JSON...")
        
        # Create a log file for failed records
        log_file = os.path.join('./..','backend', 'failed_records.log')
        failed_records = []

        # Read the JSON file
        json_data = os.path.join('./..','backend', 'DVLD.json')
        try:
            with open(json_data, 'r') as f:
                for i, line in enumerate(f):
                    try:
                        # Strip any leading commas and whitespace
                        line = line.lstrip(', \t\n\r')
                        if not line:  # Skip empty lines
                            continue
                            
                        data = json.loads(line)
                        # Map JSON data to VehiclesCreate model
                        vehicle_in = VehiclesCreate(
                            plat_num_extid=data.get('plat_num_dist', 0),
                            plat_num=data.get('plat_num', 0),
                            veh_class=data.get('veh_class', ''),
                            eng_capcity=data.get('eng_cpcty', 0),
                            fuel_type=data.get('fuel_type', ''),
                            veh_city=data.get('veh_center', '')
                        )
                        # Create vehicle in database
                        vehicle = Vehicles.model_validate(vehicle_in)
                        session.add(vehicle)
                        
                        # Commit every 1000 records to prevent memory issues
                        if i % 1000 == 0:
                            logger.info(f"Processed and committed {i} records")
                            
                    except json.JSONDecodeError as e:
                        error_msg = f"Line {i}: JSON Parse Error - {str(e)}"
                        logger.warning(error_msg)
                        failed_records.append(error_msg)
                        continue
                    except Exception as e:
                        error_msg = f"Line {i}: Error processing record - {str(e)}"
                        logger.error(error_msg)
                        failed_records.append(error_msg)
                        continue
                
                # Final commit for any remaining records
                session.commit()
                logger.info("Finished loading vehicles data")
                
                # Write failed records to log file
                if failed_records:
                    with open(log_file, 'w') as log:
                        log.write("Failed Records Log\n")
                        log.write("=================\n\n")
                        for record in failed_records:
                            log.write(f"{record}\n")
                    logger.info(f"Failed records written to {log_file}")
                else:
                    logger.info("No failed records to log")
                        
        except FileNotFoundError:
            logger.error("DVLD.json file not found")
        except Exception as e:
            logger.error(f"Error reading file: {str(e)}")

    # Initialize ANPRMinetly data
    try:
        # Get the last record from ANPRMinetly table
        last_record = session.exec(
            select(ANPRMinutely)
            .order_by(ANPRMinutely.created_at.desc())
            .limit(1)
        ).first()

        # Connect to MongoDB
        client = MongoClient(settings.MONGO_URI)
        db = client[settings.MONGO_DB]

        if last_record:
            start_date = last_record.created_at
            logger.info(f"Found last ANPRMinetly record from {start_date}")
        else:
            start_date = datetime.now() - timedelta(days=1)  # Start from 1 day ago if no records
            logger.info(f"No existing ANPRMinetly records found, starting from {start_date}")

        # Get all camera numbers from MongoDB collections
        camera_numbers = []
        for coll_name in db.list_collection_names():
            try:
                camera_numbers.append(int(coll_name))
            except ValueError:
                continue

        # For each camera, fetch and store counts from start_date to now
        now = datetime.now()
        current_time = start_date

        while current_time < now:
            next_time = current_time + timedelta(minutes=1)
            
            for cam_number in camera_numbers:
                try:
                    # Count documents in MongoDB for this time window
                    count = db[str(cam_number)].count_documents({
                        "date": {
                            "$gte": current_time,
                            "$lt": next_time
                        }
                    })

                    # Create new ANPRMinetly record
                    record = ANPRMinutely(
                        cam_number=cam_number,
                        count=count,
                        created_at=current_time,
                        updated_at=current_time
                    )
                    session.add(record)
                    
                except Exception as e:
                    logger.error(f"Error processing camera {cam_number} at {current_time}: {str(e)}")
                    continue

            # Commit every 100 records to prevent memory issues
            if len(session.new) >= 100:
                session.commit()
                logger.info(f"Committed records up to {current_time}")

            current_time = next_time

        # Final commit for any remaining records
        session.commit()
        logger.info("Finished initializing ANPRMinetly data")

    except Exception as e:
        logger.error(f"Error initializing ANPRMinetly data: {str(e)}")
    finally:
        if 'client' in locals():
            client.close()
