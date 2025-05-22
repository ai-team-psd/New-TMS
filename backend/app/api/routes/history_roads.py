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
    Roads,
)

router = APIRouter(prefix="/history-roads", tags=["history-roads"])


@router.get("/", response_model=HistoryRoadsPublics)
def read_history_roads(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve history roads with optional filtering.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    roads = session.exec(select(Roads)).all()
    if len(roads) <= 0:
        raise HTTPException(status_code=404, detail="No roads found")

    history_roads = []
    for road in roads:
        statement = (select(HistoryRoads)
                    .where(HistoryRoads.road_id == road.id)
                    .order_by(HistoryRoads.created_at.desc())
                    .limit(1))
        first_history_road = session.exec(statement).first()
        if first_history_road:
            history_roads.append(first_history_road)

    return HistoryRoadsPublics(data=history_roads, count=len(history_roads))
