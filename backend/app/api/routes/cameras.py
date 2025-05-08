import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep, get_current_active_superuser
from app.models.models import Cameras, CamerasCreate, CamerasPublic, CamerasPublics, CamerasUpdate, Message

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
