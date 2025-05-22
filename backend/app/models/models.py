from enum import Enum
import uuid
from datetime import datetime

from beanie import Document
from pydantic import EmailStr
from sqlmodel import JSON, Column, Field, Relationship, SQLModel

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