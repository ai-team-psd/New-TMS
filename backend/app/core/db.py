from sqlmodel import func, Session, create_engine, select
import json
import logging
from typing import List, Dict, Any
import os
from app import crud
from app.core.config import settings
from app.models.models import User, UserCreate, UserRole, Vehicles, VehiclesCreate, ANPRMinutely, Roads, RoadsCreate
from app.core.logger import app_logger
from app.request_api import get_road_data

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
    accident_user = session.exec(select(User).where(User.email == settings.ACCIDENT_USER)).first()
    if not accident_user:
        accident_in = UserCreate(
            email=settings.ACCIDENT_USER,
            password=settings.ACCIDENT_PASSWORD,
            is_superuser=False,
            role=UserRole.accident,
        )
        accident_user = crud.create_user(session=session, user_create=accident_in)
    maintenance_user = session.exec(select(User).where(User.email == settings.MAINTENANCE_USER)).first()
    if not maintenance_user:
        maintenance_in = UserCreate(
            email=settings.MAINTENANCE_USER,
            password=settings.MAINTENANCE_PASSWORD,
            is_superuser=False,
            role=UserRole.maintenance,
        )
        maintenance_user = crud.create_user(session=session, user_create=maintenance_in)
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

    # Initialize roads data
    roads_count = session.exec(select(func.count()).select_from(Roads)).one()
    if roads_count <= 0:
        logger.info("Loading initial roads data...")
        
        # Roads data from user request
        roads_data = [
            {
                "start_location": "31.97251678393889,35.93693736587966",
                "end_location": "31.974843367940366,35.91144035657718",
                "road_name": "Istiqlal St to circle"
            },
            {
                "start_location": "31.97557799542956,35.91237143130258",
                "end_location": "31.97238508528567,35.93683541773561",
                "road_name": "Istiqlal St from circle"
            },
            {
                "start_location": "31.97170663301244,35.90818982975463",
                "end_location": "31.958365988884623,35.89721213224594",
                "road_name": "Q. Nour St to"
            },
            {
                "start_location": "31.959990008443516,35.89805988861488",
                "end_location": "31.970859397909532,35.907551237778726",
                "road_name": "Q. Nour St from"
            },
            {
                "start_location": "31.98741972700235,35.89619420221387",
                "end_location": "32.000704644149224,35.877504933506586",
                "road_name": "Q. Rania St from 1 circle sport"
            },
            {
                "start_location": "32.000194434249195,35.87800342809456",
                "end_location": "31.987339955472223,35.8960624480319",
                "road_name": "Q. Rania St to 1 circle sport"
            },
            {
                "start_location": "32.00416788475692,35.874060732425505",
                "end_location": "32.017772478055875,35.86589827044352",
                "road_name": "Q. Rania St from 2 circle sport"
            },
            {
                "start_location": "32.01748509560014,35.86582498604562",
                "end_location": "32.00425849864585,35.873687753088795",
                "road_name": "Q. Rania St to 2 circle sport"
            },
            {
                "start_location": "32.02463420638955,35.85371143566061",
                "end_location": "32.022171159541664,35.84450531334392",
                "road_name": "Q. Rania St from 3 circle sport"
            },
            {
                "start_location": "32.02199330754828,35.84469133557329",
                "end_location": "32.02446307039784,35.85384204679974",
                "road_name": "Q. Rania St to 3 circle sport"
            },
            {
                "start_location": "32.01570410430296,35.84306933881443",
                "end_location": "32.00713157574072,35.835535118474496",
                "road_name": "King Abdullah II St 1 from circle"
            },
            {
                "start_location": "32.006935232068905,35.83549089139091",
                "end_location": "32.01537983642661,35.84314998826362",
                "road_name": "King Abdullah II St 1 to circle"
            },
            {
                "start_location": "32.00457941467083,35.831740346201265",
                "end_location": "31.959593658850395,35.84556595351997",
                "road_name": "King Abdullah II St 2 to circle 8"
            },
            {
                "start_location": "31.959605482744525,35.84574712597296",
                "end_location": "32.00464773264973,35.83214068234258",
                "road_name": "King Abdullah II St 2 from circle 8"
            }
        ]
        
        try:
            for i, road_data in enumerate(roads_data):
                logger.info(f"Processing road {i + 1}/{len(roads_data)}: {road_data['road_name']}")
                
                # Initialize default values
                distance = "0"
                duration = "0"
                duration_in_traffic = "0"
                polyline = ""
                
                try:
                    # Fetch route data from Google Maps API
                    route_data = get_road_data(
                        start=road_data["start_location"],
                        end=road_data["end_location"]
                    )
                    
                    if route_data and len(route_data) > 0:
                        route = route_data[0]  # Get the first route
                        
                        # Extract legs data (should have one leg for direct route)
                        if "legs" in route and len(route["legs"]) > 0:
                            leg = route["legs"][0]
                            
                            # Extract distance
                            if "distance" in leg:
                                distance = leg["distance"].get("text", "0")
                                logger.info(f"   • Distance: {distance}")
                            
                            # Extract duration
                            if "duration" in leg:
                                duration = leg["duration"].get("text", "0")
                                logger.info(f"   • Duration: {duration}")
                            
                            # Extract duration in traffic
                            if "duration_in_traffic" in leg:
                                duration_in_traffic = leg["duration_in_traffic"].get("text", "0")
                                logger.info(f"   • Duration in traffic: {duration_in_traffic}")
                        
                        # Extract polyline
                        if "overview_polyline" in route and "points" in route["overview_polyline"]:
                            polyline = route["overview_polyline"]["points"]
                            logger.info(f"   • Polyline: {len(polyline)} characters")
                        
                        logger.info(f"   ✅ Successfully fetched route data for {road_data['road_name']}")
                    
                except Exception as api_error:
                    logger.warning(f"   ⚠️ Failed to fetch route data for {road_data['road_name']}: {str(api_error)}")
                    logger.warning(f"   Using default values for this road")
                
                # Create road with fetched or default values
                road_in = RoadsCreate(
                    road_name=road_data["road_name"],
                    start_location=road_data["start_location"],
                    end_location=road_data["end_location"],
                    distance=distance,
                    duration=duration,
                    duration_in_traffic=duration_in_traffic,
                    polyline=polyline
                )
                
                # Create road instance
                road = Roads.model_validate(road_in)
                session.add(road)
                
                # Commit every 5 records to prevent memory issues
                if (i + 1) % 5 == 0:
                    session.commit()
                    logger.info(f"Processed and committed {i + 1} road records")
            
            # Final commit for any remaining records
            session.commit()
            logger.info(f"Successfully loaded {len(roads_data)} roads into the database")
            
        except Exception as e:
            logger.error(f"Error loading roads data: {str(e)}")
            session.rollback()

    # Initialize ANPRMinetly data with improved logic
    # try:
    #     logger.info("Starting ANPRMinutely data initialization...")
        
    #     # First, check MongoDB connectivity using utility function
    #     is_connected, connection_msg = check_mongo_connectivity(timeout_ms=5000)
    #     if not is_connected:
    #         logger.error(f"❌ MongoDB connectivity check failed: {connection_msg}")
    #         logger.error("Skipping ANPRMinutely initialization due to MongoDB connectivity issues")
    #         return
        
    #     logger.info(f"✅ {connection_msg}")
        
    #     # Get MongoDB collections information
    #     mongo_info = get_mongo_collections_info()
    #     if "error" in mongo_info:
    #         logger.error(f"❌ Failed to get MongoDB collections info: {mongo_info['error']}")
    #         return
        
    #     camera_collections = mongo_info["camera_collections"]
    #     if not camera_collections:
    #         logger.warning("No valid camera collections found in MongoDB")
    #         return
        
    #     logger.info(f"Found {mongo_info['camera_count']} camera collections: {camera_collections}")
    #     if mongo_info["other_collections"]:
    #         logger.info(f"Other collections found: {mongo_info['other_collections']}")
        
    #     # Connect to MongoDB for data processing
    #     client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)
    #     db = client[settings.MONGO_DB]
        
    #     # Get the last record from PostgreSQL ANPRMinutely table
    #     last_pg_record = session.exec(
    #         select(ANPRMinutely)
    #         .order_by(ANPRMinutely.created_at.desc())
    #         .limit(1)
    #     ).first()
        
    #     # Get the latest data timestamp available in MongoDB across all cameras
    #     latest_mongo_timestamp = None
    #     earliest_mongo_timestamp = None
        
    #     logger.info("Analyzing MongoDB data timestamps...")
    #     for cam_number in camera_collections:
    #         try:
    #             # Get the latest document from this camera collection
    #             latest_doc = db[str(cam_number)].find({}, {"date": 1}).sort("date", -1).limit(1)
    #             latest_doc = list(latest_doc)
                
    #             if latest_doc:
    #                 doc_date = latest_doc[0]["date"]
    #                 if latest_mongo_timestamp is None or doc_date > latest_mongo_timestamp:
    #                     latest_mongo_timestamp = doc_date
                
    #             # Get the earliest document for reference
    #             earliest_doc = db[str(cam_number)].find({}, {"date": 1}).sort("date", 1).limit(1)
    #             earliest_doc = list(earliest_doc)
                
    #             if earliest_doc:
    #                 doc_date = earliest_doc[0]["date"]
    #                 if earliest_mongo_timestamp is None or doc_date < earliest_mongo_timestamp:
    #                     earliest_mongo_timestamp = doc_date
                        
    #         except Exception as e:
    #             logger.warning(f"Error checking timestamps for camera {cam_number}: {str(e)}")
    #             continue
        
    #     if latest_mongo_timestamp is None:
    #         logger.warning("No valid timestamps found in MongoDB collections")
    #         return
        
    #     logger.info(f"MongoDB data range: {earliest_mongo_timestamp} to {latest_mongo_timestamp}")
        
    #     # Determine the start date for synchronization
    #     if last_pg_record:
    #         # Start from the last PostgreSQL record, but don't go beyond what's available in MongoDB
    #         start_date = max(last_pg_record.created_at, earliest_mongo_timestamp)
    #         logger.info(f"Found last PostgreSQL ANPRMinutely record from {last_pg_record.created_at}")
    #         logger.info(f"Starting synchronization from {start_date}")
    #     else:
    #         # No PostgreSQL records, start from 24 hours ago or earliest MongoDB data
    #         start_date = max(
    #             datetime.now() - timedelta(days=1),
    #             earliest_mongo_timestamp
    #         )
    #         logger.info(f"No existing ANPRMinutely records found, starting from {start_date}")
        
    #     # Don't process beyond the latest available MongoDB data
    #     end_date = min(datetime.now(), latest_mongo_timestamp)
        
    #     if start_date >= end_date:
    #         logger.info("✅ PostgreSQL data is up to date with MongoDB")
    #         return
        
    #     # Calculate estimated processing time
    #     time_diff = end_date - start_date
    #     total_minutes = int(time_diff.total_seconds() / 60)
    #     estimated_records = total_minutes * len(camera_collections)
        
    #     logger.info(f"📊 Processing statistics:")
    #     logger.info(f"   Time range: {start_date} to {end_date}")
    #     logger.info(f"   Duration: {time_diff}")
    #     logger.info(f"   Minutes to process: {total_minutes}")
    #     logger.info(f"   Camera collections: {len(camera_collections)}")
    #     logger.info(f"   Estimated records: {estimated_records}")
        
    #     # Process data in minute intervals
    #     current_time = start_date
    #     total_records = 0
    #     batch_size = 100
    #     progress_interval = 1000  # Log progress every 1000 records
        
    #     # Round down to the nearest minute
    #     current_time = current_time.replace(second=0, microsecond=0)
        
    #     while current_time < end_date:
    #         next_time = current_time + timedelta(minutes=1)
            
    #         for cam_number in camera_collections:
    #             try:
    #                 # Count documents in MongoDB for this time window
    #                 count = db[str(cam_number)].count_documents({
    #                     "date": {
    #                         "$gte": current_time,
    #                         "$lt": next_time
    #                     }
    #                 })

    #                 # Create new ANPRMinutely record
    #                 record = ANPRMinutely(
    #                     cam_number=cam_number,
    #                     count=count,
    #                     created_at=current_time,
    #                     updated_at=current_time
    #                 )
    #                 session.add(record)
    #                 total_records += 1
                    
    #             except Exception as e:
    #                 logger.error(f"Error processing camera {cam_number} at {current_time}: {str(e)}")
    #                 continue

    #         # Commit in batches to prevent memory issues and improve performance
    #         if total_records % batch_size == 0:
    #             session.commit()
    #             if total_records % progress_interval == 0:
    #                 progress_pct = (total_records / estimated_records) * 100 if estimated_records > 0 else 0
    #                 logger.info(f"📈 Progress: {total_records}/{estimated_records} records ({progress_pct:.1f}%) - up to {current_time}")

    #         current_time = next_time

    #     # Final commit for any remaining records
    #     if total_records % batch_size != 0:
    #         session.commit()
        
    #     # Close MongoDB connection
    #     client.close()
        
    #     logger.info(f"✅ ANPRMinutely initialization completed successfully")
    #     logger.info(f"📊 Final statistics:")
    #     logger.info(f"   Total records processed: {total_records}")
    #     logger.info(f"   Cameras processed: {len(camera_collections)}")
    #     logger.info(f"   Time range: {start_date} to {end_date}")
    #     logger.info(f"   Processing completed at: {datetime.now()}")

    # except Exception as e:
    #     logger.error(f"❌ Error initializing ANPRMinutely data: {str(e)}")
    #     # Rollback any uncommitted changes
    #     try:
    #         session.rollback()
    #         logger.info("Database session rolled back due to error")
    #     except Exception as rollback_error:
    #         logger.error(f"Error during rollback: {str(rollback_error)}")
    # finally:
    #     # Ensure MongoDB connection is properly closed if it exists
    #     if 'client' in locals() and client:
    #         try:
    #             client.close()
    #             logger.info("MongoDB connection closed")
    #         except Exception as close_error:
    #             logger.error(f"Error closing MongoDB connection: {str(close_error)}")
