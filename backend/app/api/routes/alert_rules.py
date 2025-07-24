"""
Alert Rules Management API

Admin-only endpoints for creating, managing, and configuring ANPR alert rules.
These endpoints allow superusers to define when and how alerts should be generated.
"""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import and_, col, delete, func, or_, select

from app.api.deps import (
    CurrentUser,
    SessionDep,
    get_current_active_superuser,
)
from app.models.models import (
    AlertRule,
    AlertRuleCreate,
    AlertRulePublic,
    AlertRulesPublic,
    AlertRuleUpdate,
    Message,
)

router = APIRouter()


@router.get("/", dependencies=[Depends(get_current_active_superuser)], response_model=AlertRulesPublic)
def read_alert_rules(
    session: SessionDep, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve alert rules (Admin only).
    
    Lists all alert rules in the system with pagination.
    Only accessible by superusers.
    """
    count_statement = select(func.count()).select_from(AlertRule)
    count = session.exec(count_statement).one()
    
    statement = select(AlertRule).offset(skip).limit(limit).order_by(AlertRule.created_at.desc())
    alert_rules = session.exec(statement).all()
    
    return AlertRulesPublic(data=alert_rules, count=count)


@router.get("/{id}", dependencies=[Depends(get_current_active_superuser)], response_model=AlertRulePublic)
def read_alert_rule(session: SessionDep, id: UUID) -> Any:
    """
    Get specific alert rule by ID (Admin only).
    
    Returns detailed information about a specific alert rule.
    """
    alert_rule = session.get(AlertRule, id)
    if not alert_rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert rule not found"
        )
    return alert_rule


@router.post("/", dependencies=[Depends(get_current_active_superuser)], response_model=AlertRulePublic)
def create_alert_rule(
    *, session: SessionDep, current_user: CurrentUser, alert_rule_in: AlertRuleCreate
) -> Any:
    """
    Create new alert rule (Admin only).
    
    Creates a new alert rule that will be evaluated against ANPR detections.
    The rule defines criteria for generating alerts based on vehicle properties.
    """
    # Validate alert rule data
    if not alert_rule_in.rule_name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rule name cannot be empty"
        )
    
    if not alert_rule_in.alert_message_template.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Alert message template cannot be empty"
        )
    
    # Check for duplicate rule names
    existing_rule = session.exec(
        select(AlertRule).where(
            col(AlertRule.rule_name).ilike(f"%{alert_rule_in.rule_name}%")
        )
    ).first()
    
    if existing_rule:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A rule with this name already exists"
        )
    
    # Create alert rule
    alert_rule = AlertRule.model_validate(
        alert_rule_in, update={"created_by": current_user.id}
    )
    session.add(alert_rule)
    session.commit()
    session.refresh(alert_rule)
    
    return alert_rule


@router.put("/{id}", dependencies=[Depends(get_current_active_superuser)], response_model=AlertRulePublic)
def update_alert_rule(
    *, session: SessionDep, id: UUID, alert_rule_in: AlertRuleUpdate
) -> Any:
    """
    Update alert rule (Admin only).
    
    Updates an existing alert rule with new configuration.
    Changes will apply to future ANPR detections.
    """
    alert_rule = session.get(AlertRule, id)
    if not alert_rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert rule not found"
        )
    
    # Validate updated data
    if alert_rule_in.rule_name is not None and not alert_rule_in.rule_name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rule name cannot be empty"
        )
    
    if (alert_rule_in.alert_message_template is not None and 
        not alert_rule_in.alert_message_template.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Alert message template cannot be empty"
        )
    
    # Check for duplicate rule names (excluding current rule)
    if alert_rule_in.rule_name:
        existing_rule = session.exec(
            select(AlertRule).where(
                and_(
                    col(AlertRule.rule_name).ilike(f"%{alert_rule_in.rule_name}%"),
                    AlertRule.id != id
                )
            )
        ).first()
        
        if existing_rule:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A rule with this name already exists"
            )
    
    # Update alert rule
    update_dict = alert_rule_in.model_dump(exclude_unset=True)
    alert_rule.sqlmodel_update(update_dict)
    session.add(alert_rule)
    session.commit()
    session.refresh(alert_rule)
    
    return alert_rule


@router.delete("/{id}", dependencies=[Depends(get_current_active_superuser)])
def delete_alert_rule(session: SessionDep, id: UUID) -> Message:
    """
    Delete alert rule (Admin only).
    
    Deletes an alert rule. This will not affect existing alerts
    that were generated by this rule.
    """
    alert_rule = session.get(AlertRule, id)
    if not alert_rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert rule not found"
        )
    
    session.delete(alert_rule)
    session.commit()
    
    return Message(message="Alert rule deleted successfully")


@router.post("/{id}/toggle", dependencies=[Depends(get_current_active_superuser)], response_model=AlertRulePublic)
def toggle_alert_rule(session: SessionDep, id: UUID) -> Any:
    """
    Enable/disable alert rule (Admin only).
    
    Toggles the active status of an alert rule.
    Inactive rules will not generate new alerts.
    """
    alert_rule = session.get(AlertRule, id)
    if not alert_rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert rule not found"
        )
    
    # Toggle the active status
    alert_rule.is_active = not alert_rule.is_active
    session.add(alert_rule)
    session.commit()
    session.refresh(alert_rule)
    
    status_text = "enabled" if alert_rule.is_active else "disabled"
    return alert_rule


@router.get("/vehicle-classes/", dependencies=[Depends(get_current_active_superuser)])
def get_vehicle_classes(session: SessionDep) -> Any:
    """
    Get all unique vehicle classes for rule configuration (Admin only).
    
    Returns a list of all vehicle classes found in the vehicles database
    to help with alert rule configuration.
    """
    from app.models.models import Vehicles
    
    # Get unique vehicle classes
    statement = select(Vehicles.veh_class).distinct().where(
        Vehicles.veh_class.is_not(None)
    )
    vehicle_classes = session.exec(statement).all()
    
    # Clean and filter the results
    unique_classes = []
    for veh_class in vehicle_classes:
        if veh_class and veh_class.strip():
            cleaned_class = veh_class.strip()
            if cleaned_class not in unique_classes:
                unique_classes.append(cleaned_class)
    
    return {
        "vehicle_classes": sorted(unique_classes),
        "total_count": len(unique_classes)
    }


@router.get("/statistics/", dependencies=[Depends(get_current_active_superuser)])
def get_alert_rule_statistics(session: SessionDep) -> Any:
    """
    Get alert rule statistics (Admin only).
    
    Returns statistics about alert rule usage and effectiveness.
    """
    from app.models.models import ANPRAlert
    
    # Count total rules
    total_rules = session.exec(select(func.count()).select_from(AlertRule)).one()
    
    # Count active rules
    active_rules = session.exec(
        select(func.count()).select_from(AlertRule).where(AlertRule.is_active == True)
    ).one()
    
    # Count alerts generated by each rule (last 30 days)
    from datetime import datetime, timedelta
    thirty_days_ago = datetime.now() - timedelta(days=30)
    
    rule_effectiveness = session.exec(
        select(AlertRule.id, AlertRule.rule_name, func.count(ANPRAlert.id).label("alert_count"))
        .join(ANPRAlert, AlertRule.id == ANPRAlert.alert_rule_id, isouter=True)
        .where(
            or_(
                ANPRAlert.created_at >= thirty_days_ago,
                ANPRAlert.created_at.is_(None)
            )
        )
        .group_by(AlertRule.id, AlertRule.rule_name)
        .order_by(func.count(ANPRAlert.id).desc())
    ).all()
    
    return {
        "total_rules": total_rules,
        "active_rules": active_rules,
        "inactive_rules": total_rules - active_rules,
        "rule_effectiveness": [
            {
                "rule_id": str(rule[0]),
                "rule_name": rule[1],
                "alerts_generated_30_days": rule[2]
            }
            for rule in rule_effectiveness
        ]
    } 