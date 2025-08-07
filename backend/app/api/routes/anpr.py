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
    ANPRData,
    ANPRDataPublic,
    ANPRDataPublics,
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
from app.mssql_utils import (
    test_mssql_connection,
    get_mssql_health_status,
    get_mssql_table_info,
    get_mssql_record_count_since,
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


@router.get("/data", response_model=ANPRDataPublics)
def read_anpr_data(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve ANPR raw data from synchronized POSTGRES records.
    """
    count_statement = select(func.count()).select_from(ANPRData)
    count = session.exec(count_statement).one()
    
    statement = select(ANPRData).offset(skip).limit(limit).order_by(ANPRData.created_at.desc())
    anpr_data = session.exec(statement).all()
    
    return ANPRDataPublics(data=anpr_data, count=count)


@router.get("/data/{read_id}", response_model=ANPRDataPublic)
def read_anpr_data_by_read_id(
    session: SessionDep, current_user: CurrentUser, read_id: int
) -> Any:
    """
    Retrieve specific ANPR data record by read_id.
    """
    anpr_record = session.exec(select(ANPRData).where(ANPRData.read_id == read_id)).first()
    if not anpr_record:
        raise HTTPException(status_code=404, detail="ANPR record not found")
    return anpr_record


@router.get("/sync/health")
def get_anpr_sync_health(current_user: CurrentUser) -> Any:
    """
    Get MSSQL synchronization health status.
    """
    try:
        health_status = get_mssql_health_status()
        return health_status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking sync health: {str(e)}")


@router.get("/sync/connection-test")
def test_mssql_connection_endpoint(current_user: CurrentUser) -> Any:
    """
    Test MSSQL database connection.
    """
    try:
        connection_result = test_mssql_connection()
        return connection_result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error testing connection: {str(e)}")


@router.get("/sync/table-info/{table_name}")
def get_mssql_table_info_endpoint(
    table_name: str, current_user: CurrentUser
) -> Any:
    """
    Get information about a specific MSSQL table.
    """
    try:
        table_info = get_mssql_table_info(table_name)
        return table_info
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting table info: {str(e)}")


@router.get("/sync/pending-count")
def get_pending_sync_count(
    session: SessionDep, current_user: CurrentUser, table_name: str = "anpr_source_table"
) -> Any:
    """
    Get count of pending records to be synchronized from MSSQL.
    """
    try:
        # Get the latest read_id from PostgreSQL
        latest_record = session.exec(
            select(ANPRData).order_by(ANPRData.read_id.desc()).limit(1)
        ).first()
        
        last_read_id = latest_record.read_id if latest_record else 0
        
        # Get count of new records in MSSQL
        success, count, error = get_mssql_record_count_since(table_name, "read_id", last_read_id)
        
        if not success:
            raise HTTPException(status_code=500, detail=error)
        
        return {
            "last_synced_read_id": last_read_id,
            "pending_records": count,
            "table_name": table_name,
            "timestamp": datetime.now()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting pending count: {str(e)}")


@router.get("/sync/stats")
def get_sync_statistics(session: SessionDep, current_user: CurrentUser) -> Any:
    """
    Get comprehensive ANPR synchronization statistics.
    """
    try:
        # PostgreSQL statistics
        total_records = session.exec(select(func.count()).select_from(ANPRData)).one()
        
        latest_record = session.exec(
            select(ANPRData).order_by(ANPRData.created_at.desc()).limit(1)
        ).first()
        
        oldest_record = session.exec(
            select(ANPRData).order_by(ANPRData.created_at.asc()).limit(1)
        ).first()
        
        # Records by camera
        camera_stats = session.exec(
            select(ANPRData.cam_number, func.count(ANPRData.id).label('count'))
            .group_by(ANPRData.cam_number)
            .order_by(func.count(ANPRData.id).desc())
        ).all()
        
        # Recent activity (last 24 hours)
        yesterday = datetime.now() - timedelta(days=1)
        recent_count = session.exec(
            select(func.count()).select_from(ANPRData)
            .where(ANPRData.created_at >= yesterday)
        ).one()
        
        return {
            "total_records": total_records,
            "latest_record": {
                "read_id": latest_record.read_id if latest_record else None,
                "created_at": latest_record.created_at if latest_record else None,
                "cam_number": latest_record.cam_number if latest_record else None,
            },
            "oldest_record": {
                "read_id": oldest_record.read_id if oldest_record else None,
                "created_at": oldest_record.created_at if oldest_record else None,
                "cam_number": oldest_record.cam_number if oldest_record else None,
            },
            "records_last_24h": recent_count,
            "camera_statistics": [
                {"cam_number": stat[0], "record_count": stat[1]} 
                for stat in camera_stats
            ],
            "timestamp": datetime.now()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting sync statistics: {str(e)}")