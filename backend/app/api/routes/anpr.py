import uuid
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.models.models import (
    ANPRDaily,
    ANPRDailyCreate,
    ANPRDailyPublic,
    ANPRDailysPublic,
    ANPRDailyUpdate,
    ANPRHourly,
    ANPRHourlyCreate,
    ANPRHourlyPublic,
    ANPRHourlysPublic,
    ANPRHourlyUpdate,
    ANPRMinutely,
    ANPRMinutelyCreate,
    ANPRMinutelyPublic,
    ANPRMinutelysPublic,
    ANPRMinutelyUpdate,
    Cameras,
    Message,
)

router = APIRouter(prefix="/anpr", tags=["anpr"])

@router.get("/minutely", response_model=ANPRMinutelysPublic)
def read_anpr_minutely(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve ANPR Minutely data.
    """
    now = datetime.now() - timedelta(minutes=5)
    cutoff_time = datetime.now() - timedelta(minutes=4)
    couter = 0
    all_cams = session.exec(select(Cameras.cam_number)).all()
    for cam in all_cams:
        count = session.exec(select(ANPRMinutely)
                             .where(ANPRMinutely.created_at >= now)
                             .where(ANPRMinutely.created_at <= cutoff_time)
                             .where(ANPRMinutely.cam_number == cam)).first()
        
        if count:
            couter += count.count

    return ANPRMinutelysPublic(data=[], count=couter)

@router.get("/hourly", response_model=ANPRHourlysPublic)
def read_anpr_hourly(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve ANPR Minutely data.
    """
    now = datetime.now()
    cutoff_time = now - timedelta(hours=1)
    couter = 0
    all_cams = session.exec(select(Cameras.cam_number)).all()
    for cam in all_cams:
        all_count = session.exec(select(ANPRMinutely)
                             .where(ANPRMinutely.created_at <= now)
                             .where(ANPRMinutely.created_at >= cutoff_time)
                             .where(ANPRMinutely.cam_number == cam)).all()
        for count in all_count:
            couter += count.count
    return ANPRHourlysPublic(data=[], count=couter)

@router.get("/daily", response_model=ANPRDailysPublic)
def read_anpr_daily(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve ANPR Minutely data.
    """
    now = datetime.now()
    cutoff_time = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    couter = 0
    all_cams = session.exec(select(Cameras.cam_number)).all()
    for cam in all_cams:
        
        all_count = session.exec(
            select(ANPRDaily)
            .where(ANPRDaily.created_at <= now)
            .where(ANPRDaily.created_at >= cutoff_time)
            .where(ANPRDaily.cam_number == cam)
        ).first()
        if all_count:
            couter += all_count.count
        else:
            couter += 0
    return ANPRDailysPublic(data=[], count=couter)


@router.get("/minutely/{cam_number}", response_model=ANPRMinutelysPublic)
def read_anpr_minutely_by_cam_number(
    session: SessionDep, current_user: CurrentUser, cam_number: int, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve ANPR Minutely data.
    """
    now = datetime.now() - timedelta(minutes=5)
    cutoff_time = datetime.now() - timedelta(minutes=4)
    all_cams = session.exec(select(Cameras.cam_number)).all()
    if cam_number not in all_cams:
        raise HTTPException(status_code=404, detail="الكاميرا غير موجودة")
    count = session.exec(select(ANPRMinutely)
                         .where(ANPRMinutely.created_at >= now)
                         .where(ANPRMinutely.created_at <= cutoff_time)
                         .where(ANPRMinutely.cam_number == cam_number)).first()
    return ANPRMinutelysPublic(data=[], count=count.count)