import uuid
from typing import Any
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep, get_current_active_superuser
from app.models.models import CameraChartLastHour, CameraChartDataLastHour, Cameras, CamerasCreate, CamerasPublic, CamerasPublics, CamerasUpdate, Message, ANPRMinutely

router = APIRouter(prefix="/cameras", tags=["cameras"])


@router.get("/", response_model=CamerasPublics)
def read_cameras(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100
) -> Any:
    """
    Retrieve cameras.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    count_statement = select(func.count()).select_from(Cameras)
    count = session.exec(count_statement).one()
    statement = select(Cameras).offset(skip).limit(limit)
    cameras = session.exec(statement).all()

    return CamerasPublics(data=cameras, count=count)


@router.get("/{id}", response_model=CamerasPublic)
def read_camera(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID
) -> Any:
    """
    Get camera by ID.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    camera = session.get(Cameras, id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    return camera


@router.post("/", response_model=CamerasPublic)
def create_camera(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    camera_in: CamerasCreate
) -> Any:
    """
    Create new camera.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    camera = Cameras.model_validate(camera_in)
    session.add(camera)
    session.commit()
    session.refresh(camera)
    return camera


@router.put("/{id}", response_model=CamerasPublic)
def update_camera(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    camera_in: CamerasUpdate,
) -> Any:
    """
    Update a camera.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    camera = session.get(Cameras, id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    update_dict = camera_in.model_dump(exclude_unset=True)
    camera.sqlmodel_update(update_dict)
    session.add(camera)
    session.commit()
    session.refresh(camera)
    return camera


@router.delete("/{id}")
def delete_camera(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID
) -> Message:
    """
    Delete a camera.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    camera = session.get(Cameras, id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    session.delete(camera)
    session.commit()
    return Message(message="Camera deleted successfully")


@router.get("/get-camera-by-count/{cam_number}", response_model=CameraChartLastHour)
def get_camera_by_count(
    session: SessionDep,
    current_user: CurrentUser,
    cam_number: int,
    filter: str = "last_hour"
) -> Any:
    """
    Get camera by count.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    now = datetime.now()
    
    if filter == "last_hour":
        # Get data from the last hour
        start_time = now - timedelta(hours=1)
        statement = (
            select(ANPRMinutely)
            .where(ANPRMinutely.cam_number == cam_number)
            .where(ANPRMinutely.created_at >= start_time)
            .where(ANPRMinutely.created_at <= now)
            .order_by(ANPRMinutely.created_at.desc())
        )
    elif filter == "evening":
        # Get data from 4 PM to 8 PM today
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_time = today.replace(hour=16)  # 4 PM
        end_time = today.replace(hour=20)    # 8 PM
        statement = (
            select(ANPRMinutely)
            .where(ANPRMinutely.cam_number == cam_number)
            .where(ANPRMinutely.created_at >= start_time)
            .where(ANPRMinutely.created_at <= end_time)
            .order_by(ANPRMinutely.created_at.desc())
        )
    elif filter == "morning":
        # Get data from 7 AM to 10 AM today
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_time = today.replace(hour=7)   # 7 AM
        end_time = today.replace(hour=10)    # 10 AM
        statement = (
            select(ANPRMinutely)
            .where(ANPRMinutely.cam_number == cam_number)
            .where(ANPRMinutely.created_at >= start_time)
            .where(ANPRMinutely.created_at <= end_time)
            .order_by(ANPRMinutely.created_at.desc())
        )
    else:
        # Default to last hour if filter is invalid
        start_time = now - timedelta(hours=1)
        statement = (
            select(ANPRMinutely)
            .where(ANPRMinutely.cam_number == cam_number)
            .where(ANPRMinutely.created_at >= start_time)
            .where(ANPRMinutely.created_at <= now)
            .order_by(ANPRMinutely.created_at.desc())
        )
    
    records = session.exec(statement).all()
    total_count = sum(record.count for record in records)
    
    # Convert to CameraChartDataLastHour format
    chart_data = [
        CameraChartDataLastHour(count=record.count, created_at=record.created_at)
        for record in records
    ]
    
    return CameraChartLastHour(total_count=total_count, data=chart_data)