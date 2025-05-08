import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.models.models import (
    Message,
    HistoryRoads,
    HistoryRoadsCreate,
    HistoryRoadsPublic,
    HistoryRoadsPublics,
    HistoryRoadsUpdate,
)

router = APIRouter(prefix="/history-roads", tags=["history-roads"])


@router.get("/", response_model=HistoryRoadsPublics)
def read_history_roads(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    road_id: uuid.UUID | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> Any:
    """
    Retrieve history roads with optional filtering.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    query = select(HistoryRoads)
    
    if road_id:
        query = query.where(HistoryRoads.road_id == road_id)
    if start_date:
        query = query.where(HistoryRoads.created_at >= start_date)
    if end_date:
        query = query.where(HistoryRoads.created_at <= end_date)

    count_statement = select(func.count()).select_from(HistoryRoads)
    count = session.exec(count_statement).one()
    
    query = query.offset(skip).limit(limit)
    history_roads = session.exec(query).all()

    return HistoryRoadsPublics(data=history_roads, count=count)


@router.get("/{id}", response_model=HistoryRoadsPublic)
def read_history_road(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Get history road by ID.
    """
    history_road = session.get(HistoryRoads, id)
    if not history_road:
        raise HTTPException(status_code=404, detail="History road not found")
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    return history_road


@router.post("/", response_model=HistoryRoadsPublic)
def create_history_road(
    session: SessionDep,
    current_user: CurrentUser,
    history_road_in: HistoryRoadsCreate,
) -> Any:
    """
    Create a new history road.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    history_road = HistoryRoads.from_orm(history_road_in)
    session.add(history_road)
    session.commit()
    session.refresh(history_road)
    return history_road


@router.put("/{id}", response_model=HistoryRoadsPublic)
def update_history_road(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    history_road_in: HistoryRoadsUpdate,
) -> Any:
    """
    Update a history road.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    history_road = session.get(HistoryRoads, id)
    if not history_road:
        raise HTTPException(status_code=404, detail="History road not found")

    history_road_data = history_road.dict(exclude_unset=True)
    update_data = history_road_in.dict(exclude_unset=True)
    for field in history_road_data:
        if field in update_data:
            setattr(history_road, field, update_data[field])

    session.add(history_road)
    session.commit()
    session.refresh(history_road)
    return history_road


@router.delete("/{id}", response_model=Message)
def delete_history_road(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Delete a history road.
    """
    history_road = session.get(HistoryRoads, id)
    if not history_road:
        raise HTTPException(status_code=404, detail="History road not found")
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    session.delete(history_road)
    session.commit()
    return Message(message="History road deleted successfully")