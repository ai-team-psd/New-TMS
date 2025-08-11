"""
ANPR Aggregation Management API

This module provides API endpoints for managing and monitoring ANPR data aggregation.
Includes manual triggers, health checks, and backfill functionality.
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlmodel import Session
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

from app.api.deps import CurrentUser
from app.services.anpr_aggregation_service import anpr_aggregation_service
from app.tasks.anpr_aggregation_tasks import manual_backfill_task

router = APIRouter()

@router.post("/aggregate/minutely", response_model=Dict[str, Any])
async def trigger_minutely_aggregation(
    current_user: CurrentUser,
    target_time: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Manually trigger minutely ANPR data aggregation.
    Useful for backfilling or testing.
    
    Args:
        target_time: Specific minute to aggregate (defaults to last completed minute)
        
    Returns:
        Aggregation results with statistics
        
    Requires:
        Superuser permissions
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="إذن غير كافي - مطلوب صلاحيات مدير النظام")
    
    try:
        result = await anpr_aggregation_service.aggregate_minutely_data(target_time)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"فشل في تجميع البيانات الدقيقية: {str(e)}")


@router.post("/aggregate/hourly", response_model=Dict[str, Any])
async def trigger_hourly_aggregation(
    current_user: CurrentUser,
    target_time: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Manually trigger hourly ANPR data aggregation.
    
    Args:
        target_time: Specific hour to aggregate (defaults to last completed hour)
        
    Returns:
        Aggregation results with statistics
        
    Requires:
        Superuser permissions
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="إذن غير كافي - مطلوب صلاحيات مدير النظام")
    
    try:
        result = await anpr_aggregation_service.aggregate_hourly_data(target_time)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"فشل في تجميع البيانات الساعية: {str(e)}")


@router.post("/aggregate/daily", response_model=Dict[str, Any]) 
async def trigger_daily_aggregation(
    current_user: CurrentUser,
    target_date: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Manually trigger daily ANPR data aggregation.
    
    Args:
        target_date: Specific date to aggregate (defaults to yesterday)
        
    Returns:
        Aggregation results with statistics
        
    Requires:
        Superuser permissions
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="إذن غير كافي - مطلوب صلاحيات مدير النظام")
    
    try:
        result = await anpr_aggregation_service.aggregate_daily_data(target_date)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"فشل في تجميع البيانات اليومية: {str(e)}")


@router.get("/health", response_model=Dict[str, Any])
async def get_aggregation_health(current_user: CurrentUser) -> Dict[str, Any]:
    """
    Get ANPR aggregation system health status.
    
    Returns:
        Health status with aggregation statistics
        
    Requires:
        Any authenticated user
    """
    try:
        result = await anpr_aggregation_service.get_aggregation_health()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"فشل في فحص حالة النظام: {str(e)}")


@router.post("/backfill", response_model=Dict[str, Any])
async def backfill_aggregations(
    current_user: CurrentUser,
    background_tasks: BackgroundTasks,
    start_date: datetime,
    end_date: datetime,
    period_type: str = "daily"  # minutely, hourly, daily
) -> Dict[str, Any]:
    """
    Backfill aggregations for a date range.
    Use with caution - can be resource intensive for large ranges.
    
    Args:
        start_date: Start date for backfill
        end_date: End date for backfill
        period_type: Type of aggregation ("minutely", "hourly", "daily")
        
    Returns:
        Acknowledgment that backfill has been started
        
    Requires:
        Superuser permissions
        
    Note:
        This runs as a background task to avoid request timeouts
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="إذن غير كافي - مطلوب صلاحيات مدير النظام")
    
    # Validate inputs
    if start_date >= end_date:
        raise HTTPException(status_code=400, detail="تاريخ البداية يجب أن يكون قبل تاريخ النهاية")
    
    if period_type not in ["minutely", "hourly", "daily"]:
        raise HTTPException(status_code=400, detail="نوع الفترة يجب أن يكون minutely أو hourly أو daily")
    
    # Calculate estimated duration for safety warnings
    duration = end_date - start_date
    estimated_periods = 0
    
    if period_type == "minutely":
        estimated_periods = int(duration.total_seconds() / 60)
    elif period_type == "hourly":
        estimated_periods = int(duration.total_seconds() / 3600)
    else:  # daily
        estimated_periods = duration.days
    
    # Warn for large backfill operations
    if estimated_periods > 1000:
        raise HTTPException(
            status_code=400, 
            detail=f"العملية كبيرة جداً: {estimated_periods} فترة. يرجى تقسيم المدى الزمني إلى أجزاء أصغر"
        )
    
    try:
        # Start backfill as background task
        background_tasks.add_task(
            manual_backfill_task,
            start_date=start_date,
            end_date=end_date,
            period_type=period_type
        )
        
        return {
            "status": "started",
            "message": "تم بدء عملية إعادة التعبئة في الخلفية",
            "start_date": start_date,
            "end_date": end_date,
            "period_type": period_type,
            "estimated_periods": estimated_periods,
            "note": "تحقق من سجلات النظام لمتابعة التقدم"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"فشل في بدء عملية إعادة التعبئة: {str(e)}")


@router.get("/statistics", response_model=Dict[str, Any])
async def get_aggregation_statistics(
    current_user: CurrentUser,
    days: int = 7
) -> Dict[str, Any]:
    """
    Get aggregation statistics for the last N days.
    
    Args:
        days: Number of days to include in statistics (default: 7)
        
    Returns:
        Aggregation statistics and trends
        
    Requires:
        Any authenticated user
    """
    if days < 1 or days > 90:
        raise HTTPException(status_code=400, detail="عدد الأيام يجب أن يكون بين 1 و 90")
    
    try:
        # This would implement detailed statistics gathering
        # For now, we'll use the health check as a basic implementation
        health = await anpr_aggregation_service.get_aggregation_health()
        
        return {
            "status": "success",
            "period_days": days,
            "current_health": health,
            "message": "إحصائيات أساسية - سيتم تطوير تفاصيل أكثر قريباً"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"فشل في جلب الإحصائيات: {str(e)}")


@router.post("/test-connection", response_model=Dict[str, Any])
async def test_aggregation_connection(current_user: CurrentUser) -> Dict[str, Any]:
    """
    Test the aggregation service database connection and basic functionality.
    
    Returns:
        Connection test results
        
    Requires:
        Superuser permissions
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="إذن غير كافي - مطلوب صلاحيات مدير النظام")
    
    try:
        # Test connection by running health check
        health = await anpr_aggregation_service.get_aggregation_health()
        
        return {
            "status": "success",
            "connection": "healthy",
            "database": "connected",
            "service": "operational",
            "health_check": health,
            "message": "جميع الاتصالات تعمل بشكل طبيعي"
        }
        
    except Exception as e:
        return {
            "status": "error",
            "connection": "failed",
            "error": str(e),
            "message": "فشل في اختبار الاتصال"
        }
