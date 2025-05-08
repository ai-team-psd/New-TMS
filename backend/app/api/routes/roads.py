import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.models.models import (
    Message,
    Roads,
    RoadsCreate,
    RoadsPublic,
    RoadsPublics,
    RoadsUpdate,
)

router = APIRouter(prefix="/roads", tags=["roads"])


@router.get("/", response_model=RoadsPublics)
def read_roads(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve roads.
    """
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(Roads)
        count = session.exec(count_statement).one()
        statement = select(Roads).offset(skip).limit(limit)
        roads = session.exec(statement).all()
    else:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    return RoadsPublics(data=roads, count=count)


@router.get("/{id}", response_model=RoadsPublic)
def read_road(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Any:
    """
    Get road by ID.
    """
    road = session.get(Roads, id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    return road


@router.post("/", response_model=RoadsPublic)
def create_road(
    *, session: SessionDep, current_user: CurrentUser, road_in: RoadsCreate
) -> Any:
    """
    Create new road.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    road = Roads.model_validate(road_in)
    session.add(road)
    session.commit()
    session.refresh(road)
    return road


@router.put("/{id}", response_model=RoadsPublic)
def update_road(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    road_in: RoadsUpdate,
) -> Any:
    """
    Update a road.
    """
    road = session.get(Roads, id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    update_dict = road_in.model_dump(exclude_unset=True)
    road.sqlmodel_update(update_dict)
    session.add(road)
    session.commit()
    session.refresh(road)
    return road


@router.delete("/{id}")
def delete_road(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Message:
    """
    Delete a road.
    """
    road = session.get(Roads, id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    session.delete(road)
    session.commit()
    return Message(message="Road deleted successfully")