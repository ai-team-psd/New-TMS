"""
Alert Monitoring and Management API

Endpoints for viewing, acknowledging, and managing ANPR alerts.
Includes real-time long polling for live alert updates.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import and_, col, func, or_, select

from app.api.deps import (
    CurrentUser,
    SessionDep,
    get_current_active_superuser,
)
from app.models.models import (
    ANPRAlert,
    ANPRAlertCreate,
    ANPRAlertPublic,
    ANPRAlertsPublic,
    ANPRAlertUpdate,
    Message,
    AlertPriority,
    AlertType,
)

router = APIRouter()


@router.get("/", response_model=ANPRAlertsPublic)
def read_alerts(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    priority: Optional[AlertPriority] = None,
    is_acknowledged: Optional[bool] = None,
    camera_number: Optional[int] = None,
    hours_back: Optional[int] = 24,
) -> Any:
    """
    Retrieve ANPR alerts with filtering.
    
    Filters available:
    - priority: Filter by alert priority (low, medium, high, critical)
    - is_acknowledged: Filter by acknowledgment status
    - camera_number: Filter by specific camera
    - hours_back: How many hours back to search (default: 24)
    """
    # Build filter conditions
    conditions = []
    
    # Time range filter
    if hours_back:
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        conditions.append(ANPRAlert.created_at >= cutoff_time)
    
    # Priority filter
    if priority:
        conditions.append(ANPRAlert.alert_priority == priority)
    
    # Acknowledgment filter
    if is_acknowledged is not None:
        conditions.append(ANPRAlert.is_acknowledged == is_acknowledged)
    
    # Camera filter
    if camera_number:
        conditions.append(ANPRAlert.camera_number == camera_number)
    
    # Build query
    where_clause = and_(*conditions) if conditions else True
    
    count_statement = select(func.count()).select_from(ANPRAlert).where(where_clause)
    count = session.exec(count_statement).one()
    
    statement = (
        select(ANPRAlert)
        .where(where_clause)
        .offset(skip)
        .limit(limit)
        .order_by(ANPRAlert.created_at.desc())
    )
    alerts = session.exec(statement).all()
    
    return ANPRAlertsPublic(data=alerts, count=count)


@router.get("/{id}", response_model=ANPRAlertPublic)
def read_alert(session: SessionDep, current_user: CurrentUser, id: UUID) -> Any:
    """
    Get specific alert by ID.
    
    Returns detailed information about a specific alert.
    """
    alert = session.get(ANPRAlert, id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found"
        )
    return alert


@router.post("/{id}/acknowledge", response_model=ANPRAlertPublic)
def acknowledge_alert(
    session: SessionDep, current_user: CurrentUser, id: UUID
) -> Any:
    """
    Acknowledge an alert.
    
    Marks an alert as acknowledged by the current user.
    This indicates the alert has been reviewed and handled.
    """
    alert = session.get(ANPRAlert, id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found"
        )
    
    if alert.is_acknowledged:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Alert is already acknowledged"
        )
    
    # Update alert
    alert.is_acknowledged = True
    alert.acknowledged_by = current_user.id
    alert.acknowledged_at = datetime.now()
    
    session.add(alert)
    session.commit()
    session.refresh(alert)
    
    return alert


@router.post("/{id}/unacknowledge", response_model=ANPRAlertPublic)
def unacknowledge_alert(
    session: SessionDep, current_user: CurrentUser, id: UUID
) -> Any:
    """
    Unacknowledge an alert.
    
    Marks an alert as unacknowledged, requiring attention again.
    """
    alert = session.get(ANPRAlert, id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found"
        )
    
    if not alert.is_acknowledged:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Alert is not acknowledged"
        )
    
    # Update alert
    alert.is_acknowledged = False
    alert.acknowledged_by = None
    alert.acknowledged_at = None
    
    session.add(alert)
    session.commit()
    session.refresh(alert)
    
    return alert


@router.post("/bulk-acknowledge")
def bulk_acknowledge_alerts(
    session: SessionDep,
    current_user: CurrentUser,
    alert_ids: list[UUID],
) -> Any:
    """
    Acknowledge multiple alerts at once.
    
    Bulk operation to acknowledge multiple alerts simultaneously.
    """
    if not alert_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No alert IDs provided"
        )
    
    if len(alert_ids) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot acknowledge more than 100 alerts at once"
        )
    
    # Get alerts to acknowledge
    alerts = session.exec(
        select(ANPRAlert).where(ANPRAlert.id.in_(alert_ids))
    ).all()
    
    if not alerts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No alerts found with provided IDs"
        )
    
    # Update alerts
    acknowledged_count = 0
    for alert in alerts:
        if not alert.is_acknowledged:
            alert.is_acknowledged = True
            alert.acknowledged_by = current_user.id
            alert.acknowledged_at = datetime.now()
            session.add(alert)
            acknowledged_count += 1
    
    session.commit()
    
    return {
        "message": f"Successfully acknowledged {acknowledged_count} alerts",
        "acknowledged_count": acknowledged_count,
        "total_requested": len(alert_ids)
    }


@router.get("/statistics/", response_model=dict)
def get_alert_statistics(
    session: SessionDep,
    current_user: CurrentUser,
    hours_back: Optional[int] = 24,
) -> Any:
    """
    Get alert statistics for dashboard.
    
    Returns statistics about alerts in the specified time period.
    """
    # Define time range
    cutoff_time = datetime.now() - timedelta(hours=hours_back) if hours_back else None
    
    # Build base query
    base_query = select(ANPRAlert)
    if cutoff_time:
        base_query = base_query.where(ANPRAlert.created_at >= cutoff_time)
    
    # Total alerts
    total_alerts = len(session.exec(base_query).all())
    
    # Unacknowledged alerts
    unacknowledged_alerts = len(session.exec(
        base_query.where(ANPRAlert.is_acknowledged == False)
    ).all())
    
    # Alerts by priority
    priority_counts = {}
    for priority in AlertPriority:
        count = len(session.exec(
            base_query.where(ANPRAlert.alert_priority == priority)
        ).all())
        priority_counts[priority.value] = count
    
    # Alerts by camera
    camera_query = select(
        ANPRAlert.camera_number, 
        func.count(ANPRAlert.id).label("count")
    )
    if cutoff_time:
        camera_query = camera_query.where(ANPRAlert.created_at >= cutoff_time)
    
    camera_alerts = session.exec(
        camera_query
        .group_by(ANPRAlert.camera_number)
        .order_by(func.count(ANPRAlert.id).desc())
    ).all()
    
    # Recent alerts (last hour)
    recent_cutoff = datetime.now() - timedelta(hours=1)
    recent_alerts = len(session.exec(
        select(ANPRAlert).where(ANPRAlert.created_at >= recent_cutoff)
    ).all())
    
    return {
        "total_alerts": total_alerts,
        "unacknowledged_alerts": unacknowledged_alerts,
        "recent_alerts_last_hour": recent_alerts,
        "alerts_by_priority": priority_counts,
        "alerts_by_camera": [
            {"camera_number": camera, "count": count}
            for camera, count in camera_alerts
        ],
        "time_range_hours": hours_back,
        "generated_at": datetime.now().isoformat()
    }


# ================================================================
# REAL-TIME LONG POLLING ENDPOINTS (Phase 2.3)
# ================================================================

@router.get("/live/poll", response_model=dict)
async def poll_for_new_alerts(
    session: SessionDep,
    current_user: CurrentUser,
    since: Optional[datetime] = Query(None, description="Return alerts created after this timestamp"),
    timeout: Optional[int] = Query(30, ge=1, le=60, description="Polling timeout in seconds"),
) -> Any:
    """
    Long polling endpoint for real-time alert updates.
    
    This endpoint implements long polling to provide near real-time updates
    of new alerts. The client can specify a 'since' timestamp to get only
    new alerts since that time.
    
    Args:
        since: ISO timestamp - only return alerts created after this time
        timeout: Polling timeout in seconds (1-60, default: 30)
    
    Returns:
        - new_alerts: List of new alerts
        - has_more: Boolean indicating if there are more alerts
        - next_since: Timestamp for next polling request
    """
    start_time = datetime.now()
    poll_interval = 2  # Check every 2 seconds
    
    # Default 'since' to 1 minute ago if not provided
    if since is None:
        since = datetime.now() - timedelta(minutes=1)
    
    while True:
        # Check for new alerts
        new_alerts = session.exec(
            select(ANPRAlert)
            .where(ANPRAlert.created_at > since)
            .order_by(ANPRAlert.created_at.asc())
            .limit(50)  # Limit to prevent overwhelming the client
        ).all()
        
        # If we have new alerts, return them
        if new_alerts:
            latest_timestamp = max(alert.created_at for alert in new_alerts)
            return {
                "new_alerts": new_alerts,
                "count": len(new_alerts),
                "has_more": len(new_alerts) >= 50,
                "next_since": latest_timestamp.isoformat(),
                "polling_duration": (datetime.now() - start_time).total_seconds()
            }
        
        # Check if we've exceeded the timeout
        elapsed = (datetime.now() - start_time).total_seconds()
        if elapsed >= timeout:
            break
        
        # Wait before next check
        await asyncio.sleep(poll_interval)
    
    # Timeout reached, return empty response
    return {
        "new_alerts": [],
        "count": 0,
        "has_more": False,
        "next_since": since.isoformat(),
        "polling_duration": timeout
    }


@router.get("/live/status", response_model=dict)
def get_live_alert_status(
    session: SessionDep,
    current_user: CurrentUser,
) -> Any:
    """
    Get current live alert status for real-time dashboard.
    
    Returns current count of unacknowledged alerts and recent activity.
    Used for real-time dashboard updates.
    """
    now = datetime.now()
    
    # Critical unacknowledged alerts
    critical_alerts = len(session.exec(
        select(ANPRAlert).where(
            and_(
                ANPRAlert.is_acknowledged == False,
                ANPRAlert.alert_priority == AlertPriority.critical
            )
        )
    ).all())
    
    # All unacknowledged alerts
    unacknowledged_alerts = len(session.exec(
        select(ANPRAlert).where(ANPRAlert.is_acknowledged == False)
    ).all())
    
    # Alerts in last 5 minutes
    recent_cutoff = now - timedelta(minutes=5)
    recent_alerts = len(session.exec(
        select(ANPRAlert).where(ANPRAlert.created_at >= recent_cutoff)
    ).all())
    
    # Most recent alert
    latest_alert = session.exec(
        select(ANPRAlert).order_by(ANPRAlert.created_at.desc()).limit(1)
    ).first()
    
    return {
        "critical_alerts": critical_alerts,
        "unacknowledged_alerts": unacknowledged_alerts,
        "recent_alerts_5min": recent_alerts,
        "latest_alert": {
            "id": str(latest_alert.id),
            "created_at": latest_alert.created_at.isoformat(),
            "priority": latest_alert.alert_priority.value,
            "camera_number": latest_alert.camera_number,
            "is_acknowledged": latest_alert.is_acknowledged
        } if latest_alert else None,
        "timestamp": now.isoformat()
    }


@router.delete("/{id}", dependencies=[Depends(get_current_active_superuser)])
def delete_alert(session: SessionDep, id: UUID) -> Message:
    """
    Delete alert (Admin only).
    
    Permanently deletes an alert from the system.
    Only superusers can delete alerts.
    """
    alert = session.get(ANPRAlert, id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found"
        )
    
    session.delete(alert)
    session.commit()
    
    return Message(message="Alert deleted successfully") 