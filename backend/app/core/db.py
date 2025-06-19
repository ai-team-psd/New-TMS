from sqlmodel import func, Session, create_engine, select
import json
import logging
from typing import List, Dict, Any
import os
from app import crud
from app.core.config import settings
from app.models.models import User, UserCreate, UserRole, Vehicles, VehiclesCreate, ANPRMinutely, Roads, RoadsCreate, Cameras, CamerasCreate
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
        print(os.getcwd())
        json_data = os.path.join('./..', 'DVLD.json')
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
                    # Import here to avoid circular import
                    from app.request_api import get_road_data
                    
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

    # Initialize cameras data
    cameras_count = session.exec(select(func.count()).select_from(Cameras)).one()
    if cameras_count <= 0:
        logger.info("Loading initial cameras data...")
        
        # Camera data from generate_cams.py
        cameras_data = [
            (1, 'CS281', '[31.9874,35.9182]', '281-شارع الاردن-دائرة الافتاء-مجمع الشمال'),
            (2, 'CS178', '[31.9368,35.9509]', '178-المنارة-امام كازية الفنار-باتجاه الجسور العشرة'),
            (3, 'CS174', '[31.9389,35.9582]', '174-المنارة-امام كازية الفنار-الجسور العشرة'),
            (4, 'CS118', '[31.938,35.8785]', '118-عبدون-دوار عبدون- ش الامويين-باتجاه الملحقية العسكرية السعودية'),
            (5, 'CS117', '[31.9585,35.8533]', '117-زهران-الثامن-باتجاه السابع'),
            (6, 'CS146', '[31.9628,35.8709]', '146-ام اذينة-السادس-باتجاه شارع مكة'),
            (7, 'CS261', '[31.9562,35.8708]', '261-الصويفية-إشارة افينيو مول-باتجاه السادس'),
            (8, 'CS121', '[31.9484,35.8703]', '121-ام اذينة-ش.الأميرة عالية-أمام عمارة رقم 8-باتجاه السادس'),
            (9, 'CS132', '[31.9463,35.876]', '132-السفارات-تقاطع السفارة الأمركية-باتجاه شارع امتداد دوار زين'),
            (10, 'CS243', '[31.9494,35.911]', '243-جبل عمان-إشارة المهاجرين-باتجاه الدوار الثالث'),
            (12, 'CS298', '[31.9872,35.9305]', '298-بسمان-ش. شرحبيل بن حسنة -امام سوبرماركت الحواس الخمسة-باتجاه ش.الاردن'),
            (13, 'CS286', '[31.9859,35.9322]', '286-حي الرواق-ش. الاقصى -باتجاه التقاطع مع ش. شفيق ارشيدات'),
            (14, 'CS179', '[31.9529,35.9659]', '179-النصر-دوار عدن-باتجاه شارع اليرموك'),
            (15, 'CS192', '[32.0161,35.8428]', '192-صويلح-إشارة الصناعة -القادم من حي الارسال'),
            (16, 'CS278', '[31.9516,35.9666]', '278-النصر -امام المركز الأمني-باتجاه دوار النصر '),
            (17, 'CS246', '[31.9527,35.9136]', '246-جبل عمان-الدوار الثاني-باتجاه الثالث'),
            (18, 'CS257', '[31.9518,35.9151]', '257-الدوار الثاني -مقابل شاورما الريم-قدوما من الثالث'),
            (19, 'CS198', '[32.0176,35.8562]', '198-صويلح-طلوع نيفين-مقابل المعلومات الجنائية بالاتجاهين'),
            (20, 'CS202', '[32.0067,35.8349]', '202-صويلح-اشارات المواصفات والمقاييس-باتجاه صويلح'),
            (21, 'CS287', '[31.9881,35.9315]', '287-حي الرواق-ش. الاقصى بعد نهاية مشروع اسكان الرياض-باتجاه دوار المشاغل'),
            (22, 'CS151', '[31.9736,35.8697]', '151-أم أذينة-شارع عبدالله غوشة-باتجاه اشارات الحدائق'),
            (23, 'CS176', '[31.9025,35.9418]', '176-سحاب-دوار الجمرك - باب الشاحنات-باتجاه سحاب'),
            (24, 'CS175', '[31.8912,35.9715]', '175-سحاب-جسر المرسيديس-دوار الرجيب'),
            (26, 'CS119', '[31.9452,35.8554]', '119-البيادر-دوار النهضة-باتجاه السفارة الأمريكية'),
            (27, 'CS163', '[31.9258,35.9899]', '163-سحاب-إشارة الغاز-باتجاه دوار البيضا'),
            (28, 'CS168', '[31.8925,35.979]', '168-سحاب-جسر المرسيدس-باتجاه دوار الشهيد'),
            (29, 'CS45', '[32.0218,35.9877]', '45-ياجوز-جسر القيادة العامة-باتجاه اشارة النبعة'),
            (30, 'CS91', '[31.8919,35.8503]', '91-ناعور-مقابل مركز ايلاف الطبي-باتجاه شارع المطار'),
            (31, 'CS92', '[31.90793,35.85472]', '92-مرج الحمام-مدرسة درة النخيل الدولية-باتجاه البحر الميت'),
            (32, 'CS94', '[31.895,35.8703]', '94-المقابلين-جامعة البتراء-باتجاه جسر ناعور'),
            (33, 'CS93', '[31.9031,35.8769]', '93-المقابلين-شارع القدس- مقابل مديرية الامن العام-باتجاه جسر ناعور'),
            (34, 'CS104', '[31.923,35.9113]', '104-شارع القدس-محطة العبويني-باتجاه اسواق الرنتيسي'),
            (35, 'CS96', '[31.9192,35.8937]', '96-الياسمين-امام بنك الاسكان-باتجاه دوار الياسمين'),
            (38, 'CS108', '[31.9037,35.9371]', '108-شارع الامير حسن-الإذاعة-باتجاه دوار ابو علندا'),
            (39, 'CS111_2', '[31.8679,35.9041]', '111_2-غمدان-قرب مدارس بيت المقدس تقاطع شارع الاميرة مقبولة مع ش كساب الجازي-باتجاه خريبة السوق'),
            (40, 'CS111_1', '[31.8679,35.9041]', '111_1-غمدان-قرب مدارس بيت المقدس تقاطع شارع الاميرة مقبولة مع ش كساب الجازي-باتجاه شارع المطار'),
            (41, 'CS114', '[31.942,35.8895]', '114-عبدون- ستاربكس-جسر عبدون'),
            (42, 'CS122', '[31.8979,35.9382]', '122-الجويدة-بعد سجن الجويدة-بالتجاه إشارة خريبة السوق'),
            (43, 'CS116', '[31.9256,35.8707]', '116-عمان- كازية المناصير-باتجاه مرج الحمام'),
            (44, 'CS129', '[31.9004,35.9344]', '129-المقابلين-دوار الحمايدة-باتجاه دوار الجمرك'),
            (45, 'CS126', '[31.86,35.891]', '126-طريق المطار-عمان ويفز-باتجاه المطار'),
            (46, 'CS127', '[31.841,35.9154]', '127-اليادودة-إشارة إسكان الصيادلة-باتجاه إشارة خريبة السوق'),
            (48, 'CS128', '[31.867,35.958]', '128-قرية سالم- السوق المركزي - امام كازية فراس الجبالي-باتجاه إشارة خريبة السوق'),
            (49, 'CS137', '[31.9468,35.8302]', '137-البيادر- المنطقة الصناعية-بتجاه ميدان الثورة العربية'),
            (50, 'CS138', '[31.9366,35.8514]', '138-طريق المطار-ميدان الثورة العربية-باتجاه محطة المناصير '),
            (53, 'CS145', '[31.9352,35.873]', '145-عبدون-كريدور عبدون-باتجاه مدرسة عبدالحميد شرف'),
            (54, 'CS140', '[31.9516,35.8501]', '140-الدوار الثامن-امام وزارة الاشغال-باتجاه جسر المطار'),
            (55, 'CS142', '[31.9431,35.8642]', '142-دير غبار-تقاطع شارع الثقافة-قدوما من صيدلية جونيا'),
            (56, 'CS147', '[31.9603,35.8675]', '147-ام اذينة-السادس-باتجاه السابع'),
            (57, 'CS144', '[31.9547,35.8327]', '144-البيادر-حديقة وادي السير-باتجاه  الثامن'),
            (58, 'CS154', '[31.9705,35.9726]', '154-ماركا-شارع الملك عبدالله الأول-باتجاه جسر المحطة'),
            (61, 'CS149', '[31.9675,35.8554]', '149-ام اذينة-شارع عبدالله غوشة-باتجاه مجمع جبر'),
            (62, 'CS157', '[31.99677,35.99442]', '157-ماركا-شارع الجيش -مقابل المحيط للاسماك-قدوما من جسر ماركا'),
            (63, 'CS160', '[31.929,35.9905]', '160-سحاب-إشارة الغاز-باتجاه جسر البيبسي'),
            (65, 'CS159', '[31.9253,35.9433]', '159-القويسمة-إشارة الشرق الأوسط - كازية جردانه-باتجاه جسر النسا'),
            (66, 'CS170', '[31.9601,35.9846]', '170-ماركا-الحزام الدائري-باتجاه مخابز الفريد'),
            (68, 'CS162', '[31.8992,35.962]', '162-سحاب-جسر المرسيدس-باتجاه دوار الجمرك'),
            (69, 'CS172', '[31.9165,35.9554]', '172-القويسمة-امانة القويسمة-مطل القويسمة بالاتجاهين'),
            (72, 'CS183', '[31.992077,35.915559]', '183-المدينة الرياضية-مقابل الشريف لفحص السيارات-باتجاه مجمع الشمال'),
            (73, 'CS185', '[31.9793,35.8361]', '185-المدينة الطبية -مقابل المدينة الطبية -باتجاه دوار الشعب'),
            (74, 'CS184', '[32.0295,35.8782]', '184-الجبيهة-امام  المركز الجغرافي الأردني-باتجاه الجمعية العلمية الملكية'),
            (75, 'CS181', '[31.9931, 35.8594]', '181-تلاع العلي-شارع وصفي التل-باتجاه دوار خلدا'),
            (76, 'CS182', '[31.9931,35.8594]', '182-خلدا-امام كلية الخوارزمي - إشارة البشيتي-باتجاه خلدا'),
            (77, 'CS187', '[32.0296,35.863]', '187-الجبيهة- إشارة الجبيهة-باتجاه دوار الاميرة بسمة'),
            (78, 'CS188', '[32.0239,35.8898]', '188-ضاحية الرشيد-شارع الأردن-باتجاه دوار المغناطيس'),
            (79, 'CS186', '[32.0276,35.8587]', '186-الجبيهة-إشارة الدوريات-باتجاه إشارة الجبيهة'),
            (80, 'CS190', '[32.0210703125623,35.8707396226961]', '190-الجبيهة-جامعة سمية -باتجاه البوابة الشمالية للجامعة الأردنية'),
            (83, 'CS197', '[32.023946,35.8507]', '197-صويلح-دوار صويلح-باتجاه إشارة الدوريات'),
            (85, 'CS196', '[31.9748,35.8429]', '196-شارع عبد الله غوشة-دوار الشعب-باتجاه دوار الشعب'),
            (86, 'CS199', '[32.0239,35.8411]', '199-صويلح-سوق صويلح-باتجاه السلط'),
            (87, 'CS200', '[32.019939,35.863575]', '200- الجامعة الأردنية-مقابل مجدي مول-باتجاه إشارة الدوريات'),
            (88, 'CS201', '[31.9935,35.8914]', '201-ضاحية الرشيد-دوار الصحافة -القادم من الدوار'),
            (89, 'CS204_2', '[31.983,35.8372]', '204_2-المدينة الطبية - من دوار المدينة الطبية-باتجاه دوار سيتي مول'),
            (90, 'CS204_1', '[31.983,35.8372]', '204_1-المدينة الطبية -من دوار سيتي مول-باتجاه دوار المدينة الطبية'),
            (98, 'CS208', '[32.0052,35.8762]', '208-الجامعة الأردنية -البوابة الجنوبية -باتجاه جسر الجامعة'),
            (100, 'CS216', '[31.9956,35.931]', '216-طبربور-إشارة طبربور -باتجاه دوار المشاغل'),
            (101, 'CS219', '[31.9948,35.9458]', '219-طبربور-امام امانة منطقة طارق-بتجاه إشارة طبربور'),
            (102, 'CS220', '[32.0131,35.9517]', '220-طبربور-دوار الدبابة -باتجاه الدوار'),
            (132, 'CS299', '[31.9894,35.893575]', '299-المدينة الرياضية-مقابل المختار مول-باتجاه دوار المدينة '),
            (147, 'CS309', '[31.9791,35.8656]', '309-تلاع العلي-شارع المدينة المنورة / مقابل سنترو-باتجاه دوار الواحة'),
            (166, 'CS131-A', '[31.9937,35.822]', '131-A-دابوق-مقابل ديوان ال قموة-باتجاه اشارة النسر'),
            (167, 'CS131-B', '[31.9937,35.8206]', '131-B-دابوق-مقابل ديوان ال قموة- باتجاه دوار خلدا'),
            (184, 'CS321_2', '[31.9773,35.9143]', '321_2-دوار الداخلية-القادم من الدوار-باتجاه  الاستقلال مول'),
            (185, 'CS321_1', '[31.9773,35.9143]', '321_1-دوار الداخلية- قرب مستشفى الاستقلال-باتجاه دوار الداخليه'),
            (187, 'CS124', '[31.8074,35.912]', '124-طريق المطار-منتزه عمان القومي-باتجاه جسر المطار'),
            (196, 'CS33_1', '[32.0512,35.8711]', '33_1-أبو نصير -شارع الأردن-امام اكاديمية نورث سيتي-باتجاه عمان'),
            (197, 'CS33_2', '[32.0512,35.8711]', '33_2-أبو نصير -شارع الأردن-امام اكاديمية نورث سيتي-باتجاه اربد'),
            (199, 'CS125', '[31.8166,35.909]', '125-جسر مادبا-مدرسة قرطاج-باتجاه مادبا'),
            (212, 'CS20', '[31.878276,36.068085]', '20-الموقر-شارع 100-باتجاه الزرقاء'),
            (215, 'CS36', '[32.096494,35.846265]', '36-البقعه-كازيه المناصير-باتجاه اربد'),
            (216, 'CS34', '[32.06405,35.8281]', '34-عين الباشا-قرب شركة اورنج-باتجاه عين الباشا البلد'),
            (239, 'CS215', '[31.9912,35.9381]', '215-طبربور-دوار المشاغل-باتجاه الزرقاء'),
            (246, 'CS55', '[32.03225,36.07716]', '55-الرصيفة -محطة وقود الوطنية-باتجاه  الزرقاء'),
            (267, 'CS193', '[32.042237,35.7819]', '193-السلط-السرو  - كازية المناصير-باتجاه صويلح'),
            (301, 'CS237_1', '[31.775658,35.804351]', '237_1-مادبا-مقابل الجامعة الألمانية -باتجاه ناعور'),
            (302, 'CS237_2', '[31.775658,35.804351]', '237_2-مادبا-مقابل الجامعة الألمانية -باتجاه مأدبا البلد'),
            (308, 'CS171', '[31.97146,35.9702]', '171-ماركا-إدارة السير المركزية-باتجاه المحطة'),
            (326, 'CS37', '[32.12596,35.85532]', '37-عين الباشا-قرب جسر سلحوب-باتجاه البقعه'),
            (356, 'CS191', '[32.0251,35.8419]', '191-صويلح-جسر صويلح-باتجاه البقعة'),
            (361, 'CS322', '[31.9773,35.9045]', '322-دوار الداخلية-امام المركز الثقافي-باتجاه دوار المدينة'),
            (60, 'CS150', '[31.9564,35.8464]', '150-البيادر-البيادر-باتجاه  الثامن'),
            (81, 'CS189', '[31.9689,35.8346]', '189-الجندويل-امام اسواق السلام  -قدوما من دوار الشعب'),
            (82, 'CS194', '[31.9936,35.8607]', '194-تلاع العلي-شارع وصفي التل امام كازية الهويدي-باتجاه دوار الواحة'),
            (84, 'CS195', '[31.9763,35.8578]', '195-شارع مكة-تقاطع الحرمين-باتجاه دوار الشعب'),
            (91, 'CS203', '[31.9951,35.8351]', '203-خلدا-دوار خلدا-باتجاه إشارة البنك العربي'),
            (95, 'CS205', '[31.9882,35.8668]', '205-تلاع العلي-امام حبيبة - دوار الواحة-باتجاه الكيلو'),
            (97, 'CS209', '[32.0304,35.874]', '209-الجبيهة-إشارة التعليم العالي-باتجاه إشارة المنهل'),
            (103, 'CS245', '[31.9544,35.9038]', '245-جبل عمان-السفارة الإيرانية-باتجاه الدوار الثالث'),
            (105, 'CS254', '[31.957,35.8921]', '254-جبل عمان-أمام السفارة الكويتية-الدوار الرابع-باتجاه الخامس'),
            (106, 'CS253', '[31.9537,35.8963]', '253-عبدون-جسر عبدون-باتجاه الرابع'),
            (107, 'CS251', '[31.9835,35.8918]', '251-تلاع العلي-بن العميد - شارع الجاردنز-باتجاه دوار الواحة'),
            (110, 'CS259', '[31.96541,35.88497]', '259-وادي صقرة-االدوار الخامس-باتجاه إشارات وادي صقرة'),
            (115, 'CS266', '[31.9375,35.8876]', '266-عبدون-امام السفارة السورية -باتجاه الشرطة النسائية'),
            (119, 'CS270_1', '[31.9727,35.9294]', '270_1-النزهة- القادم من ش الاستقلال-باتجاه دوار النزهة'),
            (120, 'CS279', '[31.946,35.9191]', '279-المهاجرين-حديقة رأس العين-باتجاه إشارة المهاجرين'),
            (121, 'CS273', '[31.9563,35.9393]', '273-وادي الحدادة-قدوما من قصر رغدان-باتجاه شارع الأردن'),
            (126, 'CS284', '[31.9757,35.9308]', '284-شارع الاستقلال- كازية جوبترول-باتجاه دوار الداخلية '),
            (128, 'CS289', '[31.97087,35.940355]', '289-شارع الاستقلال -  مقابل مختبرات الامانة-باتجاه جسر القصور'),
            (140, 'CS255', '[31.9593,35.8976]', '255-جبل عمان-قبل مدخل رئاسة الوزراء-باتجاه الرابع'),
            (141, 'CS283', '[31.992379,35.915391]', '283-شارع الشهيد-امام الشريف لفحص السيارات-باتجاه دوار المدينة '),
            (143, 'CS303', '[31.9883,35.8753]', '303-الشميساني-الجاردنز-امام عالية المركزي-باتجاه دوار الواحة'),
            (144, 'CS304', '[31.9662,35.9018]', '304-العبدلي-بوليفارد / خلف روتانا-باتجاه دوار المخابرات'),
            (146, 'CS308', '[31.9801,35.8933]', '308-الشميساني-شارع الكومودور-امام فندق جاردينيا'),
            (148, 'CS310', '[31.9656,35.8876]', '310-الشميساني-شارع عرار- اشارات وادي صقرة-باتجاه اشارات الحدائق'),
            (149, 'CS311', '[31.9665,35.8925]', '311-الشميساني-مجمع بنك الاسكان الجديد-باتجاه تقاطع الشميساني'),
            (151, 'CS313', '[31.977,35.88804]', '313-الشميساني-قبل اشارة الديز ان-باتجاه اشارات وادي صقرة'),
            (159, 'CS323_1', '[31.9708,35.913]', '323_1-جبل الحسين-امام مديرية صحة عمان -باتجاه اشارات فراس'),
            (160, 'CS323_2', '[31.9708,35.913]', '323_2-جبل الحسين-امام مديرية صحة عمان -باتجاه دوار الداخليه'),
            (163, 'CS328', '[31.9658,35.897]', '328-الشميساني-خلف مركز هيا-باتجاه اشارات الحدائق'),
            (170, 'CS244-A', '[31.9508,35.9218]', '244-A-جبل عمان-الدوار الأول-باتجاه الثاني'),
            (171, 'CS244-B', '[31.95,35.9245]', '244-B-جبل عمان-الدوار الأول ش الرينبو-باتجاه البنك الأهلي'),
            (198, 'CS143', '[31.9457,35.8472]', '143-البيادر- ميدان الثورة العربية-بتجاه المنطقة الصناعية'),
            (204, 'CS206', '[31.9994,35.8731]', '206-تلاع العلي-امام مستشفى ابن الهيثم-باتجاه جسر الجامعة'),
            (208, 'CS305', '[31.9655,35.8829]', '305-تلاع العلي-شارع مكة المكرمة-القادم من تقاطع الحرمين-باتجاه مجمع جبر'),
            (220, 'CS35', '[32.108853,35.856891]', '35-سلحوب-جسر سلحوب-باتجاه عمان شارع الاردن'),
            (222, 'CS28', '[31.699347,35.954034]', '28-الجيزه-بلدية الجيزة-باتجاه عمان'),
            (237, 'CS141', '[31.9652,35.8433]', '141-الجندويل-امام شركة زين-باتجاه دوار الشعب'),
            (240, 'CS268_2', '[31.9609,35.8765]', '268_2-ام اذينة الشرقي-بين الخامس والسادس-باتجاه الخامس '),
            (241, 'CS268_1', '[31.9609,35.8765]', '268_1-ام اذينة الشرقي-بين الخامس والسادس-باتجاه السادس'),
        ]
        
        try:
            for i, cam_data in enumerate(cameras_data):
                logger.info(f"Processing camera {i + 1}/{len(cameras_data)}: {cam_data[1]}")
                
                # Parse location coordinates
                cam_location_str = cam_data[2].replace('[', '').replace(']', '')
                cam_coords = cam_location_str.split(',')
                
                if len(cam_coords) == 2:
                    cam_location = {
                        "lat": float(cam_coords[0].strip()),
                        "lng": float(cam_coords[1].strip())
                    }
                else:
                    logger.warning(f"Invalid coordinates for camera {cam_data[1]}: {cam_data[2]}")
                    cam_location = {"lat": 0.0, "lng": 0.0}
                
                # Create camera record
                camera_in = CamerasCreate(
                    cam_number=cam_data[0],
                    cam_name=cam_data[1],
                    cam_location=cam_location,
                    description=cam_data[3]
                )
                
                # Create camera instance
                camera = Cameras.model_validate(camera_in)
                session.add(camera)
                
                # Commit every 10 records to prevent memory issues
                if (i + 1) % 10 == 0:
                    session.commit()
                    logger.info(f"Processed and committed {i + 1} camera records")
            
            # Final commit for any remaining records
            session.commit()
            logger.info(f"Successfully loaded {len(cameras_data)} cameras into the database")
            
        except Exception as e:
            logger.error(f"Error loading cameras data: {str(e)}")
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
