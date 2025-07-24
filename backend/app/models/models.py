from enum import Enum
import uuid
from datetime import datetime

from beanie import Document
from pydantic import EmailStr
from sqlmodel import JSON, Column, Field, Relationship, SQLModel
from sqlalchemy import BigInteger

class AccidentStatus(str, Enum):
    pending = "pending"
    resolved = "resolved"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"

class UserRole(str, Enum):
    admin = "admin"
    user = "user"
    accident = "accident"
    camera = "camera"
    road = "road"
    vehicle = "vehicle"
    ai_surveillance = "ai_surveillance"
    maintenance = "maintenance"

# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)
    role: UserRole | None = Field(default=UserRole.user)

# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=40)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=40)
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=40)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=40)
    new_password: str = Field(min_length=8, max_length=40)


# Database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)
    maintenance_updates: list["MaintenanceUpdate"] = Relationship(back_populates="user")


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(ItemBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    title: str = Field(max_length=255)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=40)


# Minutely Table
class ANPRMinutelyBase(SQLModel):
    cam_number: int = Field(index=True)
    count: int

class ANPRMinutely(ANPRMinutelyBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)


class ANPRMinutelyCreate(ANPRMinutelyBase):
    pass

class ANPRMinutelyUpdate(ANPRMinutelyBase):
    pass

class ANPRMinutelyPublic(ANPRMinutelyBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

class ANPRMinutelysPublic(SQLModel):
    data: list[ANPRMinutelyPublic]
    count: int



# Hourly Table
class ANPRHourlyBase(SQLModel):
    cam_number: int = Field(index=True)
    count: int

class ANPRHourly(ANPRHourlyBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)


class ANPRHourlyCreate(ANPRHourlyBase):
    pass

class ANPRHourlyUpdate(ANPRHourlyBase):
    pass

class ANPRHourlyPublic(ANPRHourlyBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

class ANPRHourlysPublic(SQLModel):
    data: list[ANPRHourlyPublic]
    count: int


# Daily Table
class ANPRDailyBase(SQLModel):
    cam_number: int = Field(index=True)
    count: int

class ANPRDaily(ANPRDailyBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)


class ANPRDailyCreate(ANPRDailyBase):
    pass

class ANPRDailyUpdate(ANPRDailyBase):
    pass

class ANPRDailyPublic(ANPRDailyBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

class ANPRDailysPublic(SQLModel):
    data: list[ANPRDailyPublic]
    count: int

class ANPRData(Document):
    read_id: str
    date: datetime
    number_vehicle: str
    number_cam: str

    class Settings:
        name = "anpr_data"


class CamerasBase(SQLModel):
    cam_number: int = Field(index=True)
    cam_name: str
    cam_location: dict = Field(default_factory=dict, sa_column=Column(JSON))
    description: str

class Cameras(CamerasBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)


class CamerasPublic(CamerasBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

class CamerasPublics(SQLModel):
    data: list[CamerasPublic]
    count: int

class CamerasCreate(CamerasBase):
    pass

class CamerasUpdate(CamerasBase):
    pass

class VehiclesBase(SQLModel):
    plat_num_extid: int = Field(index=True)
    plat_num: int = Field(index=True)
    veh_class: str = Field(max_length=4000)
    eng_capcity: int = Field()
    fuel_type: str = Field(max_length=4000)
    veh_city: str = Field(max_length=4000)
    veh_need: bool | None = Field(default=False, nullable=True)

class Vehicles(VehiclesBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)

class VehiclesPublic(VehiclesBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

class VehiclesPublics(SQLModel):
    data: list[VehiclesPublic]
    count: int

class VehiclesCreate(VehiclesBase):
    pass

class VehiclesUpdate(VehiclesBase):
    pass


# Roads Table
class RoadsBase(SQLModel):
    """Base model for Roads."""
    road_name: str = Field(max_length=255)
    start_location: str = Field(max_length=255)
    end_location: str = Field(max_length=255)
    distance: str = Field(max_length=50)
    duration: str = Field(max_length=50)
    duration_in_traffic: str = Field(max_length=50)
    duration_in_traffic_time: str | None = Field(max_length=50, nullable=True, default=None)
    duration_time: str | None = Field(max_length=50, nullable=True, default=None)
    polyline: str = Field(max_length=4000)

class Roads(RoadsBase, table=True):
    """Database model for Roads."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)
    history: list["HistoryRoads"] = Relationship(back_populates="road")
    maintenance_records: list["RoadMaintenance"] = Relationship(back_populates="road")
    # traffic_monitoring relationship removed - related to matrix API functionality


class RoadsPublic(RoadsBase):
    """Public response model for Roads."""
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class RoadsPublics(SQLModel):
    """Collection response model for Roads."""
    data: list[RoadsPublic]
    count: int


class RoadsCreate(RoadsBase):
    """Create request model for Roads."""
    pass


class RoadsUpdate(RoadsBase):
    """Update request model for Roads."""
    road_name: str | None = Field(default=None, max_length=255)
    start_location: str | None = Field(default=None, max_length=255)
    end_location: str | None = Field(default=None, max_length=255)
    distance: str | None = Field(default=None, max_length=50)
    duration: str | None = Field(default=None, max_length=50)
    duration_in_traffic: str | None = Field(default=None, max_length=50)
    polyline: str | None = Field(default=None, max_length=4000)


# History Roads Table
class HistoryRoadsBase(SQLModel):
    """Base model for HistoryRoads."""
    road_name: str = Field(max_length=255)
    start_location: str = Field(max_length=255)
    end_location: str = Field(max_length=255)
    distance: str = Field(max_length=50)
    duration: str = Field(max_length=50)
    duration_in_traffic: str = Field(max_length=50)
    duration_in_traffic_time: str | None = Field(max_length=50, nullable=True, default=None)
    duration_time: str | None = Field(max_length=50, nullable=True, default=None)
    polyline: str = Field(max_length=4000)
    traffic_conditions: str = Field(max_length=255)
    weather_conditions: str = Field(max_length=255)
    source: str = Field(max_length=255)

    api_response: dict = Field(default_factory=dict, sa_column=Column(JSON))


class HistoryRoads(HistoryRoadsBase, table=True):
    """Database model for HistoryRoads."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    road_id: uuid.UUID = Field(
        foreign_key="roads.id",
        nullable=False,
        ondelete="CASCADE",
    )
    road: Roads | None = Relationship(back_populates="history")
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)


class HistoryRoadsPublic(HistoryRoadsBase):
    """Public response model for HistoryRoads."""
    id: uuid.UUID
    road_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class HistoryRoadsPublics(SQLModel):
    """Collection response model for HistoryRoads."""
    data: list[HistoryRoadsPublic]
    count: int


class HistoryRoadsCreate(HistoryRoadsBase):
    """Create request model for HistoryRoads."""
    road_id: uuid.UUID


class HistoryRoadsUpdate(HistoryRoadsBase):
    """Update request model for HistoryRoads."""
    road_name: str | None = Field(default=None, max_length=255)
    start_location: str | None = Field(default=None, max_length=255)
    end_location: str | None = Field(default=None, max_length=255)
    distance: str | None = Field(default=None, max_length=50)
    duration: str | None = Field(default=None, max_length=50)
    duration_in_traffic: str | None = Field(default=None, max_length=50)
    polyline: str | None = Field(default=None, max_length=4000)
    traffic_conditions: str | None = Field(default=None, max_length=255)
    weather_conditions: str | None = Field(default=None, max_length=255)
    source: str | None = Field(default=None, max_length=255)
    api_response: dict | None = Field(default=None)

class CameraChartDataLastHour(SQLModel):
    count: int
    created_at: datetime

class CameraChartLastHour(SQLModel):
    total_count: int
    data: list[CameraChartDataLastHour]

class AccidentBase(SQLModel):
    city: str | None = Field(default=None)
    name_caller: str | None = Field(default=None)
    phone_caller: str | None = Field(default=None)
    number_vehicles: int | None = Field(default=None)
    number_injury: int | None = Field(default=None)
    number_death: int | None = Field(default=None)
    road_name: str | None = Field(default=None)
    latitude: float
    longitude: float
    description: str | None = Field(default=None)
    responser_name: str | None = Field(default=None)
    responser_phone: str | None = Field(default=None)
    cad_number: str | None = Field(default=None)

class Accident(AccidentBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    number_accident: int = Field(default=0)
    status: AccidentStatus = Field(default=AccidentStatus.pending)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)

class AccidentPublic(AccidentBase):
    id: uuid.UUID
    number_accident: int
    status: str
    created_at: datetime
    updated_at: datetime

class AccidentsPublic(SQLModel):
    data: list[AccidentPublic]
    count: int

class AccidentCreate(AccidentBase):
    pass

class AccidentUpdate(AccidentBase):
    status: str


# AI Surveillance System Models

class AIDetectionType(str, Enum):
    """Types of AI detections supported by the surveillance system."""
    person = "person"
    vehicle = "vehicle"
    object = "object"
    face = "face"
    license_plate = "license_plate"
    anomaly = "anomaly"
    crowd = "crowd"
    fire = "fire"
    weapon = "weapon"
    accident = "accident"


class AIAlertSeverity(str, Enum):
    """Severity levels for AI surveillance alerts."""
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class AIModelStatus(str, Enum):
    """Status of AI models in the surveillance system."""
    active = "active"
    inactive = "inactive"
    training = "training"
    error = "error"
    maintenance = "maintenance"


# AI Models Management
class AIModelsBase(SQLModel):
    """Base model for AI surveillance models."""
    name: str = Field(max_length=255, index=True)
    ai_type: AIDetectionType
    version: str = Field(max_length=50)
    description: str | None = Field(default=None, max_length=1000)
    accuracy: float | None = Field(default=None, ge=0.0, le=1.0)
    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    is_enabled: bool = Field(default=True)
    config: dict = Field(default_factory=dict, sa_column=Column(JSON))

    model_config = {"protected_namespaces": ()}


class AIModels(AIModelsBase, table=True):
    """Database model for AI surveillance models."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    status: AIModelStatus = Field(default=AIModelStatus.inactive)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)
    
    # Relationships
    detections: list["AIDetections"] = Relationship(back_populates="ai_model")
    alerts: list["AIAlerts"] = Relationship(back_populates="ai_model")


class AIModelsPublic(AIModelsBase):
    """Public response model for AI models."""
    id: uuid.UUID
    status: AIModelStatus
    created_at: datetime
    updated_at: datetime


class AIModelsPublics(SQLModel):
    """Collection response model for AI models."""
    data: list[AIModelsPublic]
    count: int


class AIModelsCreate(AIModelsBase):
    """Create request model for AI models."""
    pass


class AIModelsUpdate(AIModelsBase):
    """Update request model for AI models."""
    name: str | None = Field(default=None, max_length=255)
    ai_type: AIDetectionType | None = Field(default=None)
    version: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=1000)
    accuracy: float | None = Field(default=None, ge=0.0, le=1.0)
    confidence_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    is_enabled: bool | None = Field(default=None)
    status: AIModelStatus | None = Field(default=None)
    config: dict | None = Field(default=None)


# AI Detections
class AIDetectionsBase(SQLModel):
    """Base model for AI detections."""
    camera_id: uuid.UUID = Field(foreign_key="cameras.id", index=True)
    detection_type: AIDetectionType
    confidence_score: float = Field(ge=0.0, le=1.0)
    bounding_box: dict | None = Field(default=None, sa_column=Column(JSON))
    detection_metadata: dict = Field(default_factory=dict, sa_column=Column(JSON))
    image_path: str | None = Field(default=None, max_length=500)
    video_path: str | None = Field(default=None, max_length=500)
    frame_timestamp: datetime | None = Field(default=None)
    location: dict | None = Field(default=None, sa_column=Column(JSON))


class AIDetections(AIDetectionsBase, table=True):
    """Database model for AI detections."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    ai_model_id: uuid.UUID = Field(foreign_key="aimodels.id", nullable=False)
    processed_at: datetime = Field(default_factory=datetime.now, index=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    
    # Relationships
    ai_model: AIModels | None = Relationship(back_populates="detections")
    alerts: list["AIAlerts"] = Relationship(back_populates="detection")


class AIDetectionsPublic(AIDetectionsBase):
    """Public response model for AI detections."""
    id: uuid.UUID
    ai_model_id: uuid.UUID
    processed_at: datetime
    created_at: datetime


class AIDetectionsPublics(SQLModel):
    """Collection response model for AI detections."""
    data: list[AIDetectionsPublic]
    count: int


class AIDetectionsCreate(AIDetectionsBase):
    """Create request model for AI detections."""
    ai_model_id: uuid.UUID


class AIDetectionsUpdate(AIDetectionsBase):
    """Update request model for AI detections."""
    detection_type: AIDetectionType | None = Field(default=None)
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    bounding_box: dict | None = Field(default=None)
    detection_metadata: dict | None = Field(default=None)
    image_path: str | None = Field(default=None, max_length=500)
    video_path: str | None = Field(default=None, max_length=500)
    frame_timestamp: datetime | None = Field(default=None)
    location: dict | None = Field(default=None)


# AI Alerts
class AIAlertsBase(SQLModel):
    """Base model for AI surveillance alerts."""
    alert_type: AIDetectionType
    severity: AIAlertSeverity
    title: str = Field(max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    is_acknowledged: bool = Field(default=False)
    acknowledged_by: uuid.UUID | None = Field(default=None, foreign_key="user.id")
    acknowledged_at: datetime | None = Field(default=None)
    auto_resolved: bool = Field(default=False)
    resolved_at: datetime | None = Field(default=None)
    action_taken: str | None = Field(default=None, max_length=1000)


class AIAlerts(AIAlertsBase, table=True):
    """Database model for AI surveillance alerts."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    detection_id: uuid.UUID = Field(foreign_key="aidetections.id", nullable=False)
    ai_model_id: uuid.UUID = Field(foreign_key="aimodels.id", nullable=False)
    camera_id: uuid.UUID = Field(foreign_key="cameras.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)
    
    # Relationships
    detection: AIDetections | None = Relationship(back_populates="alerts")
    ai_model: AIModels | None = Relationship(back_populates="alerts")


class AIAlertsPublic(AIAlertsBase):
    """Public response model for AI alerts."""
    id: uuid.UUID
    detection_id: uuid.UUID
    ai_model_id: uuid.UUID
    camera_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class AIAlertsPublics(SQLModel):
    """Collection response model for AI alerts."""
    data: list[AIAlertsPublic]
    count: int


class AIAlertsCreate(AIAlertsBase):
    """Create request model for AI alerts."""
    detection_id: uuid.UUID
    ai_model_id: uuid.UUID
    camera_id: uuid.UUID


class AIAlertsUpdate(AIAlertsBase):
    """Update request model for AI alerts."""
    alert_type: AIDetectionType | None = Field(default=None)
    severity: AIAlertSeverity | None = Field(default=None)
    title: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    is_acknowledged: bool | None = Field(default=None)
    acknowledged_by: uuid.UUID | None = Field(default=None)
    acknowledged_at: datetime | None = Field(default=None)
    auto_resolved: bool | None = Field(default=None)
    resolved_at: datetime | None = Field(default=None)
    action_taken: str | None = Field(default=None, max_length=1000)


# AI Analytics and Statistics
class AIAnalyticsBase(SQLModel):
    """Base model for AI surveillance analytics."""
    camera_id: uuid.UUID = Field(foreign_key="cameras.id", index=True)
    ai_model_id: uuid.UUID = Field(foreign_key="aimodels.id", index=True)
    detection_type: AIDetectionType
    total_detections: int = Field(default=0, ge=0)
    high_confidence_detections: int = Field(default=0, ge=0)
    alerts_generated: int = Field(default=0, ge=0)
    false_positives: int = Field(default=0, ge=0)
    accuracy_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    period_start: datetime
    period_end: datetime


class AIAnalytics(AIAnalyticsBase, table=True):
    """Database model for AI surveillance analytics."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)


class AIAnalyticsPublic(AIAnalyticsBase):
    """Public response model for AI analytics."""
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class AIAnalyticsPublics(SQLModel):
    """Collection response model for AI analytics."""
    data: list[AIAnalyticsPublic]
    count: int


class AIAnalyticsCreate(AIAnalyticsBase):
    """Create request model for AI analytics."""
    pass


class AIAnalyticsUpdate(AIAnalyticsBase):
    """Update request model for AI analytics."""
    total_detections: int | None = Field(default=None, ge=0)
    high_confidence_detections: int | None = Field(default=None, ge=0)
    alerts_generated: int | None = Field(default=None, ge=0)
    false_positives: int | None = Field(default=None, ge=0)
    accuracy_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    period_start: datetime | None = Field(default=None)
    period_end: datetime | None = Field(default=None)


# AI Surveillance Dashboard Models
class AISurveillanceDashboard(SQLModel):
    """Dashboard model for AI surveillance overview."""
    total_active_models: int
    total_cameras_monitored: int
    total_detections_today: int
    total_alerts_today: int
    unacknowledged_alerts: int
    critical_alerts: int
    system_health_score: float
    top_detection_types: list[dict]
    recent_alerts: list[AIAlertsPublic]
    camera_performance: list[dict]


class AIModelPerformance(SQLModel):
    """Model performance metrics."""
    ai_model_id: uuid.UUID
    ai_model_name: str
    detection_type: AIDetectionType
    total_detections: int
    accuracy_rate: float
    false_positive_rate: float
    processing_time_avg: float
    last_updated: datetime

    model_config = {"protected_namespaces": ()}


class AICameraStatus(SQLModel):
    """Camera status for AI surveillance."""
    camera_id: uuid.UUID
    camera_name: str
    is_online: bool
    active_models: list[str]
    detections_last_hour: int
    alerts_last_hour: int
    last_detection: datetime | None
    health_status: str

# Roads Maintenance System

class MaintenanceStatus(str, Enum):
    """Status of road maintenance operations."""
    scheduled = "scheduled"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"
    pending_approval = "pending_approval"
    delayed = "delayed"


class MaintenancePriority(str, Enum):
    """Priority levels for road maintenance."""
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"
    emergency = "emergency"


class MaintenanceType(str, Enum):
    """Types of road maintenance operations."""
    routine = "routine"
    preventive = "preventive"
    corrective = "corrective"
    emergency = "emergency"
    resurfacing = "resurfacing"
    pothole_repair = "pothole_repair"
    line_marking = "line_marking"
    sign_maintenance = "sign_maintenance"
    drainage = "drainage"
    bridge_repair = "bridge_repair"


class RoadMaintenanceBase(SQLModel):
    """Base model for Road Maintenance."""
    road_id: uuid.UUID = Field(foreign_key="roads.id", index=True)
    maintenance_type: MaintenanceType
    priority: MaintenancePriority = Field(default=MaintenancePriority.medium)
    title: str = Field(max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    planned_start_date: datetime
    planned_end_date: datetime | None = Field(default=None)
    actual_start_date: datetime | None = Field(default=None)
    actual_end_date: datetime | None = Field(default=None)
    estimated_cost: float | None = Field(default=None, ge=0)
    actual_cost: float | None = Field(default=None, ge=0)
    contractor_name: str | None = Field(default=None, max_length=255)
    contractor_contact: str | None = Field(default=None, max_length=255)
    work_crew_size: int | None = Field(default=None, ge=1)
    equipment_used: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    materials_used: dict = Field(default_factory=dict, sa_column=Column(JSON))
    affected_lanes: str | None = Field(default=None, max_length=100)
    traffic_impact: str | None = Field(default=None, max_length=500)
    weather_conditions: str | None = Field(default=None, max_length=255)
    safety_measures: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    completion_notes: str | None = Field(default=None, max_length=2000)
    quality_rating: int | None = Field(default=None, ge=1, le=5)
    requires_follow_up: bool = Field(default=False)
    follow_up_date: datetime | None = Field(default=None)
    assigned_to: uuid.UUID | None = Field(default=None, foreign_key="user.id")
    approved_by: uuid.UUID | None = Field(default=None, foreign_key="user.id")
    location_coordinates: dict | None = Field(default=None, sa_column=Column(JSON))
    before_photos: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    after_photos: list[str] = Field(default_factory=list, sa_column=Column(JSON))


class RoadMaintenance(RoadMaintenanceBase, table=True):
    """Database model for Road Maintenance."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    maintenance_number: str = Field(unique=True, index=True, max_length=50)
    status: MaintenanceStatus = Field(default=MaintenanceStatus.scheduled, index=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)
    
    # Relationships
    road: Roads | None = Relationship(back_populates="maintenance_records")
    updates: list["MaintenanceUpdate"] = Relationship(back_populates="maintenance")


class RoadMaintenancePublic(RoadMaintenanceBase):
    """Public response model for Road Maintenance."""
    id: uuid.UUID
    maintenance_number: str
    status: MaintenanceStatus
    created_at: datetime
    updated_at: datetime


class RoadMaintenancePublics(SQLModel):
    """Collection response model for Road Maintenance."""
    data: list[RoadMaintenancePublic]
    count: int


class RoadMaintenanceCreate(RoadMaintenanceBase):
    """Create request model for Road Maintenance."""
    pass


class RoadMaintenanceUpdate(RoadMaintenanceBase):
    """Update request model for Road Maintenance."""
    road_id: uuid.UUID | None = Field(default=None)
    maintenance_type: MaintenanceType | None = Field(default=None)
    priority: MaintenancePriority | None = Field(default=None)
    title: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    planned_start_date: datetime | None = Field(default=None)
    planned_end_date: datetime | None = Field(default=None)
    actual_start_date: datetime | None = Field(default=None)
    actual_end_date: datetime | None = Field(default=None)
    estimated_cost: float | None = Field(default=None, ge=0)
    actual_cost: float | None = Field(default=None, ge=0)
    contractor_name: str | None = Field(default=None, max_length=255)
    contractor_contact: str | None = Field(default=None, max_length=255)
    work_crew_size: int | None = Field(default=None, ge=1)
    equipment_used: list[str] | None = Field(default=None)
    materials_used: dict | None = Field(default=None)
    affected_lanes: str | None = Field(default=None, max_length=100)
    traffic_impact: str | None = Field(default=None, max_length=500)
    weather_conditions: str | None = Field(default=None, max_length=255)
    safety_measures: list[str] | None = Field(default=None)
    completion_notes: str | None = Field(default=None, max_length=2000)
    quality_rating: int | None = Field(default=None, ge=1, le=5)
    requires_follow_up: bool | None = Field(default=None)
    follow_up_date: datetime | None = Field(default=None)
    assigned_to: uuid.UUID | None = Field(default=None)
    approved_by: uuid.UUID | None = Field(default=None)
    location_coordinates: dict | None = Field(default=None)
    before_photos: list[str] | None = Field(default=None)
    after_photos: list[str] | None = Field(default=None)
    status: MaintenanceStatus | None = Field(default=None)


# Maintenance Updates/Progress Tracking
class MaintenanceUpdateBase(SQLModel):
    """Base model for Maintenance Updates."""
    maintenance_id: uuid.UUID = Field(foreign_key="roadmaintenance.id", index=True)
    update_type: str = Field(max_length=100)  # progress, issue, completion, etc.
    title: str = Field(max_length=255)
    description: str
    progress_percentage: int | None = Field(default=None, ge=0, le=100)
    photos: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    updated_by: uuid.UUID = Field(foreign_key="user.id")
    weather_impact: str | None = Field(default=None, max_length=255)
    delays_encountered: str | None = Field(default=None, max_length=500)
    next_steps: str | None = Field(default=None, max_length=500)


class MaintenanceUpdate(MaintenanceUpdateBase, table=True):
    """Database model for Maintenance Updates."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    
    # Relationships
    maintenance: RoadMaintenance | None = Relationship(back_populates="updates")
    user: User | None = Relationship(back_populates="maintenance_updates")


class MaintenanceUpdatePublic(MaintenanceUpdateBase):
    """Public response model for Maintenance Updates."""
    id: uuid.UUID
    created_at: datetime


class MaintenanceUpdatePublics(SQLModel):
    """Collection response model for Maintenance Updates."""
    data: list[MaintenanceUpdatePublic]
    count: int


class MaintenanceUpdateCreate(MaintenanceUpdateBase):
    """Create request model for Maintenance Updates."""
    pass


class MaintenanceUpdateUpdate(MaintenanceUpdateBase):
    """Update request model for Maintenance Updates."""
    maintenance_id: uuid.UUID | None = Field(default=None)
    update_type: str | None = Field(default=None, max_length=100)
    title: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None)
    progress_percentage: int | None = Field(default=None, ge=0, le=100)
    photos: list[str] | None = Field(default=None)
    updated_by: uuid.UUID | None = Field(default=None)
    weather_impact: str | None = Field(default=None, max_length=255)
    delays_encountered: str | None = Field(default=None, max_length=500)
    next_steps: str | None = Field(default=None, max_length=500)


# Maintenance Dashboard Models
class MaintenanceDashboard(SQLModel):
    """Dashboard model for maintenance overview."""
    total_scheduled: int
    total_in_progress: int
    total_completed_this_month: int
    total_overdue: int
    urgent_maintenance: int
    average_completion_time: float
    total_cost_this_month: float
    efficiency_score: float
    upcoming_maintenance: list[RoadMaintenancePublic]
    recent_completions: list[RoadMaintenancePublic]
    maintenance_by_type: dict
    maintenance_by_priority: dict


class MaintenanceStatistics(SQLModel):
    """Statistics model for maintenance analytics."""
    period_start: datetime
    period_end: datetime
    total_maintenance_jobs: int
    completed_jobs: int
    on_time_completion_rate: float
    average_cost_per_job: float
    most_common_maintenance_type: str
    roads_with_most_maintenance: list[dict]
    contractor_performance: list[dict]
    monthly_trends: list[dict]


class ANPRDataBase(SQLModel):
    cam_number: int = Field(default=0, index=True)
    plate_number: str = Field(default="", index=True)
    read_id: int = Field(default=0, sa_column=Column(BigInteger, index=True))

class ANPRData(ANPRDataBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)

class ANPRDataPublic(ANPRDataBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

class ANPRDataPublics(SQLModel):
    data: list[ANPRDataPublic]
    count: int

class ANPRDataCreate(ANPRDataBase):
    cam_number: int
    plate_number: str
    read_id: int
    created_at: datetime

class ANPRDataUpdate(ANPRDataBase):
    cam_number: int | None = Field(default=None)
    plate_number: str | None = Field(default=None)
    read_id: int | None = Field(default=None)
    created_at: datetime | None = Field(default=None)
    updated_at: datetime | None = Field(default=None)


# ================================================================
# ANPR ALERT SYSTEM MODELS
# ================================================================

class AlertPriority(str, Enum):
    """Priority levels for ANPR alerts."""
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class AlertType(str, Enum):
    """Types of ANPR alerts."""
    veh_need = "veh_need"
    veh_class = "veh_class"
    both = "both"


class NotificationChannel(str, Enum):
    """Notification channels for alerts."""
    dashboard = "dashboard"
    email = "email"
    sms = "sms"
    push = "push"


# ================================================================
# PHASE 1.1: Alert Configuration Models
# ================================================================

class AlertRuleBase(SQLModel):
    """Base model for alert configuration rules."""
    rule_name: str = Field(max_length=255, index=True)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool = Field(default=True, index=True)
    alert_priority: AlertPriority = Field(default=AlertPriority.medium)
    vehicle_classes: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    check_veh_need: bool = Field(default=True)
    alert_message_template: str = Field(max_length=1000)
    notification_channels: list[NotificationChannel] = Field(default_factory=list, sa_column=Column(JSON))


class AlertRule(AlertRuleBase, table=True):
    """Database model for alert configuration rules."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_by: uuid.UUID = Field(foreign_key="user.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)
    
    # Relationships
    alerts: list["ANPRAlert"] = Relationship(back_populates="alert_rule")


class AlertRulePublic(AlertRuleBase):
    """Public response model for alert rules."""
    id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


class AlertRulesPublic(SQLModel):
    """Collection response model for alert rules."""
    data: list[AlertRulePublic]
    count: int


class AlertRuleCreate(AlertRuleBase):
    """Create request model for alert rules."""
    pass


class AlertRuleUpdate(AlertRuleBase):
    """Update request model for alert rules."""
    rule_name: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = Field(default=None)
    alert_priority: AlertPriority | None = Field(default=None)
    vehicle_classes: list[str] | None = Field(default=None)
    check_veh_need: bool | None = Field(default=None)
    alert_message_template: str | None = Field(default=None, max_length=1000)
    notification_channels: list[NotificationChannel] | None = Field(default=None)


# ================================================================
# PHASE 1.2: Alert Instance Models
# ================================================================

class ANPRAlertBase(SQLModel):
    """Base model for generated ANPR alerts."""
    alert_rule_id: uuid.UUID = Field(foreign_key="alertrule.id", index=True)
    anpr_data_id: uuid.UUID = Field(foreign_key="anprdata.id", index=True)
    vehicle_id: uuid.UUID | None = Field(foreign_key="vehicles.id", index=True, default=None)
    camera_number: int = Field(index=True)
    plate_number: str = Field(max_length=50, index=True)
    alert_type: AlertType
    alert_priority: AlertPriority
    alert_message: str = Field(max_length=1000)
    is_acknowledged: bool = Field(default=False, index=True)
    acknowledged_by: uuid.UUID | None = Field(foreign_key="user.id", default=None)
    acknowledged_at: datetime | None = Field(default=None)
    detection_timestamp: datetime = Field(index=True)
    location_data: dict | None = Field(default=None, sa_column=Column(JSON))
    vehicle_metadata: dict | None = Field(default=None, sa_column=Column(JSON))


class ANPRAlert(ANPRAlertBase, table=True):
    """Database model for ANPR alerts."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)
    updated_at: datetime = Field(default_factory=datetime.now, index=True)
    
    # Relationships
    alert_rule: AlertRule | None = Relationship(back_populates="alerts")
    anpr_data: ANPRData | None = Relationship()
    vehicle: Vehicles | None = Relationship()
    acknowledged_user: User | None = Relationship()


class ANPRAlertPublic(ANPRAlertBase):
    """Public response model for ANPR alerts."""
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ANPRAlertsPublic(SQLModel):
    """Collection response model for ANPR alerts."""
    data: list[ANPRAlertPublic]
    count: int


class ANPRAlertCreate(ANPRAlertBase):
    """Create request model for ANPR alerts."""
    pass


class ANPRAlertUpdate(ANPRAlertBase):
    """Update request model for ANPR alerts."""
    alert_message: str | None = Field(default=None, max_length=1000)
    is_acknowledged: bool | None = Field(default=None)
    acknowledged_by: uuid.UUID | None = Field(default=None)
    acknowledged_at: datetime | None = Field(default=None)
    location_data: dict | None = Field(default=None)
    vehicle_metadata: dict | None = Field(default=None)


# ================================================================
# PHASE 1.3: Alert Statistics Models
# ================================================================

class AlertStatistics(SQLModel):
    """Model for alert analytics and statistics."""
    total_alerts_today: int
    alerts_by_priority: dict
    alerts_by_camera: dict
    alerts_by_vehicle_class: dict
    response_time_avg: float
    acknowledgment_rate: float
    unacknowledged_alerts: int
    critical_alerts: int
    alerts_last_hour: int
    top_cameras: list[dict]
    recent_alerts: list[ANPRAlertPublic]


class CountReceiversBase(SQLModel):
    """Base model for alert receivers."""
    track_id: str | None = Field(default=None)
    vehicle_type: uuid.UUID | None = Field(default=None, index=True)
    timestamp: str | None = Field(default=None)
    line_id: str | None = Field(default=None)
    direction: str | None = Field(default=None)

class CountReceivers(CountReceiversBase, table=True):
    """Database model for alert Count receivers."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)

class CountReceiversPublic(CountReceiversBase):
    """Public response model for alert receivers."""
    id: uuid.UUID
    created_at: datetime

class CountReceiversPublics(SQLModel):
    """Collection response model for alert receivers."""
    data: list[CountReceiversPublic]
    count: int

class CountReceiversCreate(CountReceiversBase):
    pass

# For Alert speed Slow_speed and Reduced_speed

class AlertSpeedReceiversBase(SQLModel):
    """Base model for alert receivers."""
    vehicle_id: str | None = Field(default=None)
    speed: str | None = Field(default=None, index=True)
    timestamp: str | None = Field(default=None)
    alert_type: str | None = Field(default=None)

class AlertSpeedReceivers(AlertSpeedReceiversBase, table=True):
    """Database model for alert receivers."""
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now, index=True)

class AlertSpeedReceiversPublic(AlertSpeedReceiversBase):
    """Public response model for alert receivers."""
    id: uuid.UUID
    created_at: datetime

class AlertSpeedReceiversPublics(SQLModel):
    """Collection response model for alert receivers."""
    data: list[AlertSpeedReceiversPublic]
    count: int

class AlertSpeedReceiversCreate(AlertSpeedReceiversBase):
    pass
