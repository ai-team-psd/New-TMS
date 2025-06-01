import uuid
from typing import Any
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Query
from sqlmodel import func, select, and_, or_

from app.api.deps import CurrentUser, SessionDep
from app.models.models import (
    # AI Models
    AIModels, AIModelsCreate, AIModelsPublic, AIModelsPublics, AIModelsUpdate,
    # AI Detections
    AIDetections, AIDetectionsCreate, AIDetectionsPublic, AIDetectionsPublics, AIDetectionsUpdate,
    # AI Alerts
    AIAlerts, AIAlertsCreate, AIAlertsPublic, AIAlertsPublics, AIAlertsUpdate,
    # AI Analytics
    AIAnalytics, AIAnalyticsCreate, AIAnalyticsPublic, AIAnalyticsPublics, AIAnalyticsUpdate,
    # Dashboard Models
    AISurveillanceDashboard, AIModelPerformance, AICameraStatus,
    # Enums
    AIDetectionType, AIAlertSeverity, AIModelStatus,
    # Common
    Message, UserRole
)

router = APIRouter(prefix="/ai-surveillance", tags=["ai-surveillance"])


def check_ai_surveillance_permissions(current_user: CurrentUser) -> None:
    """Check if user has AI surveillance permissions."""
    if not (current_user.is_superuser or current_user.role in [UserRole.admin, UserRole.ai_surveillance]):
        raise HTTPException(status_code=403, detail="Not enough permissions for AI surveillance")


# AI Models Routes
@router.get("/models", response_model=AIModelsPublics)
def read_ai_models(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    ai_type: AIDetectionType | None = None,
    status: AIModelStatus | None = None,
    is_enabled: bool | None = None
) -> Any:
    """
    Retrieve AI models with optional filtering.
    """
    check_ai_surveillance_permissions(current_user)

    count_statement = select(func.count()).select_from(AIModels)
    statement = select(AIModels).offset(skip).limit(limit)

    # Apply filters
    filters = []
    if ai_type:
        filters.append(AIModels.ai_type == ai_type)
    if status:
        filters.append(AIModels.status == status)
    if is_enabled is not None:
        filters.append(AIModels.is_enabled == is_enabled)

    if filters:
        count_statement = count_statement.where(and_(*filters))
        statement = statement.where(and_(*filters))

    count = session.exec(count_statement).one()
    models = session.exec(statement).all()

    return AIModelsPublics(data=models, count=count)


@router.get("/models/{id}", response_model=AIModelsPublic)
def read_ai_model(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID
) -> Any:
    """
    Get AI model by ID.
    """
    check_ai_surveillance_permissions(current_user)

    model = session.get(AIModels, id)
    if not model:
        raise HTTPException(status_code=404, detail="AI model not found")
    return model


@router.post("/models", response_model=AIModelsPublic)
def create_ai_model(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    model_in: AIModelsCreate
) -> Any:
    """
    Create new AI model.
    """
    check_ai_surveillance_permissions(current_user)

    model = AIModels.model_validate(model_in)
    session.add(model)
    session.commit()
    session.refresh(model)
    return model


@router.put("/models/{id}", response_model=AIModelsPublic)
def update_ai_model(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    model_in: AIModelsUpdate,
) -> Any:
    """
    Update an AI model.
    """
    check_ai_surveillance_permissions(current_user)

    model = session.get(AIModels, id)
    if not model:
        raise HTTPException(status_code=404, detail="AI model not found")

    update_dict = model_in.model_dump(exclude_unset=True)
    model.sqlmodel_update(update_dict)
    model.updated_at = datetime.now()
    session.add(model)
    session.commit()
    session.refresh(model)
    return model


@router.delete("/models/{id}")
def delete_ai_model(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID
) -> Message:
    """
    Delete an AI model.
    """
    check_ai_surveillance_permissions(current_user)

    model = session.get(AIModels, id)
    if not model:
        raise HTTPException(status_code=404, detail="AI model not found")

    session.delete(model)
    session.commit()
    return Message(message="AI model deleted successfully")


# AI Detections Routes
@router.get("/detections", response_model=AIDetectionsPublics)
def read_ai_detections(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    camera_id: uuid.UUID | None = None,
    ai_model_id: uuid.UUID | None = None,
    detection_type: AIDetectionType | None = None,
    min_confidence: float | None = Query(None, ge=0.0, le=1.0),
    start_date: datetime | None = None,
    end_date: datetime | None = None
) -> Any:
    """
    Retrieve AI detections with optional filtering.
    """
    check_ai_surveillance_permissions(current_user)

    count_statement = select(func.count()).select_from(AIDetections)
    statement = select(AIDetections).offset(skip).limit(limit).order_by(AIDetections.created_at.desc())

    # Apply filters
    filters = []
    if camera_id:
        filters.append(AIDetections.camera_id == camera_id)
    if ai_model_id:
        filters.append(AIDetections.ai_model_id == ai_model_id)
    if detection_type:
        filters.append(AIDetections.detection_type == detection_type)
    if min_confidence:
        filters.append(AIDetections.confidence_score >= min_confidence)
    if start_date:
        filters.append(AIDetections.created_at >= start_date)
    if end_date:
        filters.append(AIDetections.created_at <= end_date)

    if filters:
        count_statement = count_statement.where(and_(*filters))
        statement = statement.where(and_(*filters))

    count = session.exec(count_statement).one()
    detections = session.exec(statement).all()

    return AIDetectionsPublics(data=detections, count=count)


@router.get("/detections/{id}", response_model=AIDetectionsPublic)
def read_ai_detection(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID
) -> Any:
    """
    Get AI detection by ID.
    """
    check_ai_surveillance_permissions(current_user)

    detection = session.get(AIDetections, id)
    if not detection:
        raise HTTPException(status_code=404, detail="AI detection not found")
    return detection


@router.post("/detections", response_model=AIDetectionsPublic)
def create_ai_detection(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    detection_in: AIDetectionsCreate
) -> Any:
    """
    Create new AI detection.
    """
    check_ai_surveillance_permissions(current_user)

    detection = AIDetections.model_validate(detection_in)
    session.add(detection)
    session.commit()
    session.refresh(detection)
    return detection


@router.put("/detections/{id}", response_model=AIDetectionsPublic)
def update_ai_detection(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    detection_in: AIDetectionsUpdate,
) -> Any:
    """
    Update an AI detection.
    """
    check_ai_surveillance_permissions(current_user)

    detection = session.get(AIDetections, id)
    if not detection:
        raise HTTPException(status_code=404, detail="AI detection not found")

    update_dict = detection_in.model_dump(exclude_unset=True)
    detection.sqlmodel_update(update_dict)
    session.add(detection)
    session.commit()
    session.refresh(detection)
    return detection


@router.delete("/detections/{id}")
def delete_ai_detection(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID
) -> Message:
    """
    Delete an AI detection.
    """
    check_ai_surveillance_permissions(current_user)

    detection = session.get(AIDetections, id)
    if not detection:
        raise HTTPException(status_code=404, detail="AI detection not found")

    session.delete(detection)
    session.commit()
    return Message(message="AI detection deleted successfully")


# AI Alerts Routes
@router.get("/alerts", response_model=AIAlertsPublics)
def read_ai_alerts(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    severity: AIAlertSeverity | None = None,
    is_acknowledged: bool | None = None,
    camera_id: uuid.UUID | None = None,
    alert_type: AIDetectionType | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None
) -> Any:
    """
    Retrieve AI alerts with optional filtering.
    """
    check_ai_surveillance_permissions(current_user)

    count_statement = select(func.count()).select_from(AIAlerts)
    statement = select(AIAlerts).offset(skip).limit(limit).order_by(AIAlerts.created_at.desc())

    # Apply filters
    filters = []
    if severity:
        filters.append(AIAlerts.severity == severity)
    if is_acknowledged is not None:
        filters.append(AIAlerts.is_acknowledged == is_acknowledged)
    if camera_id:
        filters.append(AIAlerts.camera_id == camera_id)
    if alert_type:
        filters.append(AIAlerts.alert_type == alert_type)
    if start_date:
        filters.append(AIAlerts.created_at >= start_date)
    if end_date:
        filters.append(AIAlerts.created_at <= end_date)

    if filters:
        count_statement = count_statement.where(and_(*filters))
        statement = statement.where(and_(*filters))

    count = session.exec(count_statement).one()
    alerts = session.exec(statement).all()

    return AIAlertsPublics(data=alerts, count=count)


@router.get("/alerts/{id}", response_model=AIAlertsPublic)
def read_ai_alert(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID
) -> Any:
    """
    Get AI alert by ID.
    """
    check_ai_surveillance_permissions(current_user)

    alert = session.get(AIAlerts, id)
    if not alert:
        raise HTTPException(status_code=404, detail="AI alert not found")
    return alert


@router.post("/alerts", response_model=AIAlertsPublic)
def create_ai_alert(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    alert_in: AIAlertsCreate
) -> Any:
    """
    Create new AI alert.
    """
    check_ai_surveillance_permissions(current_user)

    alert = AIAlerts.model_validate(alert_in)
    session.add(alert)
    session.commit()
    session.refresh(alert)
    return alert


@router.put("/alerts/{id}", response_model=AIAlertsPublic)
def update_ai_alert(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    alert_in: AIAlertsUpdate,
) -> Any:
    """
    Update an AI alert.
    """
    check_ai_surveillance_permissions(current_user)

    alert = session.get(AIAlerts, id)
    if not alert:
        raise HTTPException(status_code=404, detail="AI alert not found")

    update_dict = alert_in.model_dump(exclude_unset=True)
    alert.sqlmodel_update(update_dict)
    alert.updated_at = datetime.now()
    session.add(alert)
    session.commit()
    session.refresh(alert)
    return alert


@router.patch("/alerts/{id}/acknowledge")
def acknowledge_ai_alert(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    action_taken: str | None = None
) -> Message:
    """
    Acknowledge an AI alert.
    """
    check_ai_surveillance_permissions(current_user)

    alert = session.get(AIAlerts, id)
    if not alert:
        raise HTTPException(status_code=404, detail="AI alert not found")

    alert.is_acknowledged = True
    alert.acknowledged_by = current_user.id
    alert.acknowledged_at = datetime.now()
    alert.updated_at = datetime.now()
    if action_taken:
        alert.action_taken = action_taken

    session.add(alert)
    session.commit()
    return Message(message="AI alert acknowledged successfully")


@router.delete("/alerts/{id}")
def delete_ai_alert(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID
) -> Message:
    """
    Delete an AI alert.
    """
    check_ai_surveillance_permissions(current_user)

    alert = session.get(AIAlerts, id)
    if not alert:
        raise HTTPException(status_code=404, detail="AI alert not found")

    session.delete(alert)
    session.commit()
    return Message(message="AI alert deleted successfully")


# AI Analytics Routes
@router.get("/analytics", response_model=AIAnalyticsPublics)
def read_ai_analytics(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    camera_id: uuid.UUID | None = None,
    ai_model_id: uuid.UUID | None = None,
    detection_type: AIDetectionType | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None
) -> Any:
    """
    Retrieve AI analytics with optional filtering.
    """
    check_ai_surveillance_permissions(current_user)

    count_statement = select(func.count()).select_from(AIAnalytics)
    statement = select(AIAnalytics).offset(skip).limit(limit).order_by(AIAnalytics.created_at.desc())

    # Apply filters
    filters = []
    if camera_id:
        filters.append(AIAnalytics.camera_id == camera_id)
    if ai_model_id:
        filters.append(AIAnalytics.ai_model_id == ai_model_id)
    if detection_type:
        filters.append(AIAnalytics.detection_type == detection_type)
    if start_date:
        filters.append(AIAnalytics.period_start >= start_date)
    if end_date:
        filters.append(AIAnalytics.period_end <= end_date)

    if filters:
        count_statement = count_statement.where(and_(*filters))
        statement = statement.where(and_(*filters))

    count = session.exec(count_statement).one()
    analytics = session.exec(statement).all()

    return AIAnalyticsPublics(data=analytics, count=count)


@router.post("/analytics", response_model=AIAnalyticsPublic)
def create_ai_analytics(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    analytics_in: AIAnalyticsCreate
) -> Any:
    """
    Create new AI analytics record.
    """
    check_ai_surveillance_permissions(current_user)

    analytics = AIAnalytics.model_validate(analytics_in)
    session.add(analytics)
    session.commit()
    session.refresh(analytics)
    return analytics


# Dashboard Routes
@router.get("/dashboard", response_model=AISurveillanceDashboard)
def get_ai_surveillance_dashboard(
    session: SessionDep,
    current_user: CurrentUser
) -> Any:
    """
    Get AI surveillance dashboard overview.
    """
    check_ai_surveillance_permissions(current_user)

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Get active models count
    active_models_count = session.exec(
        select(func.count()).select_from(AIModels).where(AIModels.status == AIModelStatus.active)
    ).one()
    
    # Get monitored cameras count (cameras with active AI models)
    monitored_cameras_count = session.exec(
        select(func.count(func.distinct(AIDetections.camera_id))).select_from(AIDetections)
    ).one()
    
    # Get today's detections count
    detections_today_count = session.exec(
        select(func.count()).select_from(AIDetections).where(AIDetections.created_at >= today)
    ).one()
    
    # Get today's alerts count
    alerts_today_count = session.exec(
        select(func.count()).select_from(AIAlerts).where(AIAlerts.created_at >= today)
    ).one()
    
    # Get unacknowledged alerts count
    unacknowledged_alerts_count = session.exec(
        select(func.count()).select_from(AIAlerts).where(AIAlerts.is_acknowledged == False)
    ).one()
    
    # Get critical alerts count
    critical_alerts_count = session.exec(
        select(func.count()).select_from(AIAlerts).where(
            and_(AIAlerts.severity == AIAlertSeverity.critical, AIAlerts.is_acknowledged == False)
        )
    ).one()
    
    # Calculate system health score (simplified)
    total_models = session.exec(select(func.count()).select_from(AIModels)).one()
    health_score = (active_models_count / max(total_models, 1)) * 100 if total_models > 0 else 100
    
    # Get recent alerts (last 10)
    recent_alerts_statement = select(AIAlerts).order_by(AIAlerts.created_at.desc()).limit(10)
    recent_alerts = session.exec(recent_alerts_statement).all()
    
    return AISurveillanceDashboard(
        total_active_models=active_models_count,
        total_cameras_monitored=monitored_cameras_count,
        total_detections_today=detections_today_count,
        total_alerts_today=alerts_today_count,
        unacknowledged_alerts=unacknowledged_alerts_count,
        critical_alerts=critical_alerts_count,
        system_health_score=health_score,
        top_detection_types=[],  # TODO: Implement aggregation query
        recent_alerts=recent_alerts,
        camera_performance=[]  # TODO: Implement camera performance metrics
    )


@router.get("/models/{id}/performance", response_model=AIModelPerformance)
def get_ai_model_performance(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    days: int = Query(7, ge=1, le=365)
) -> Any:
    """
    Get AI model performance metrics.
    """
    check_ai_surveillance_permissions(current_user)

    model = session.get(AIModels, id)
    if not model:
        raise HTTPException(status_code=404, detail="AI model not found")

    start_date = datetime.now() - timedelta(days=days)
    
    # Get total detections for the period
    total_detections = session.exec(
        select(func.count()).select_from(AIDetections).where(
            and_(AIDetections.ai_model_id == id, AIDetections.created_at >= start_date)
        )
    ).one()
    
    # Calculate accuracy rate (simplified - using model's accuracy field)
    accuracy_rate = model.accuracy or 0.0
    
    # Calculate false positive rate (simplified)
    false_positive_rate = 0.1  # TODO: Implement actual calculation
    
    # Calculate average processing time (simplified)
    processing_time_avg = 0.5  # TODO: Implement actual calculation
    
    return AIModelPerformance(
        ai_model_id=model.id,
        ai_model_name=model.name,
        detection_type=model.ai_type,
        total_detections=total_detections,
        accuracy_rate=accuracy_rate,
        false_positive_rate=false_positive_rate,
        processing_time_avg=processing_time_avg,
        last_updated=model.updated_at
    ) 