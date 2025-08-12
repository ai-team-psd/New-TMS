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
from app.core.logger import app_logger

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


@router.post("/historical-backfill", response_model=Dict[str, Any])
async def trigger_historical_backfill(
    current_user: CurrentUser,
    background_tasks: BackgroundTasks,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Trigger one-time historical ANPR data backfill.
    
    This endpoint processes existing historical data from the earliest records
    up to the point where live aggregation began (2025-08-11). It's designed
    to be run once to catch up on historical data.
    
    Args:
        start_date: Start date for backfill (defaults to earliest record: 2025-02-13)
        end_date: End date for backfill (defaults to 2025-08-10 to avoid conflicts)
        dry_run: If true, only shows what would be processed without doing it
        
    Returns:
        Backfill operation status and progress information
        
    Requires:
        Superuser permissions (this is a system-level operation)
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="إذن غير كافي - مطلوب صلاحيات مدير النظام")
    
    # Validate date range
    if start_date and end_date and start_date >= end_date:
        raise HTTPException(status_code=400, detail="تاريخ البداية يجب أن يكون قبل تاريخ النهاية")
    
    # Safety check - prevent conflicts with live system
    if end_date and end_date >= datetime(2025, 8, 11):
        raise HTTPException(
            status_code=400, 
            detail="تاريخ النهاية يجب أن يكون قبل 2025-08-11 لتجنب التعارض مع النظام المباشر"
        )
    
    try:
        if dry_run:
            # For dry run, we'll do a quick analysis
            default_start = start_date or datetime(2025, 2, 13, 0, 0, 0)
            default_end = end_date or datetime(2025, 8, 10, 23, 59, 59)
            
            total_days = (default_end.date() - default_start.date()).days + 1
            
            # Quick sample check of first few days
            sample_info = []
            current_date = default_start.replace(hour=0, minute=0, second=0, microsecond=0)
            for i in range(min(5, total_days)):
                day_already_processed = await anpr_aggregation_service._day_already_processed(current_date)
                day_end = current_date + timedelta(days=1)
                record_count = await anpr_aggregation_service._get_daily_record_count(current_date, day_end)
                
                sample_info.append({
                    "date": current_date.strftime("%Y-%m-%d"),
                    "already_processed": day_already_processed,
                    "record_count": record_count,
                    "action": "skip" if day_already_processed else "process"
                })
                
                current_date = day_end
            
            return {
                "status": "dry_run_completed",
                "message": "تحليل أولي للبيانات التاريخية",
                "date_range": {
                    "start": default_start.strftime("%Y-%m-%d"),
                    "end": default_end.strftime("%Y-%m-%d"),
                    "total_days": total_days
                },
                "sample_analysis": sample_info,
                "note": "هذا تحليل أولي فقط - لم يتم معالجة أي بيانات"
            }
        
        else:
            # Start actual backfill in background task
            background_tasks.add_task(
                run_historical_backfill_background,
                start_date=start_date,
                end_date=end_date
            )
            
            return {
                "status": "started",
                "message": "بدأت عملية استرداد البيانات التاريخية في الخلفية",
                "note": "يمكنك مراقبة التقدم من خلال السجلات أو استخدام نقطة /health",
                "estimated_duration": "عدة ساعات اعتماداً على حجم البيانات"
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"فشل في بدء استرداد البيانات التاريخية: {str(e)}")


async def run_historical_backfill_background(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """
    Background task to run historical backfill.
    This runs independently and logs progress.
    """
    try:
        app_logger.info("🚀 Starting historical ANPR backfill via API...")
        
        result = await anpr_aggregation_service.backfill_historical_data(
            start_date=start_date,
            end_date=end_date
        )
        
        if result["status"] == "completed_successfully":
            app_logger.info(
                f"✅ Historical backfill completed successfully: "
                f"{result['processed_days']} days processed, "
                f"{result['total_records_processed']:,} records processed"
            )
        else:
            app_logger.warning(
                f"⚠️ Historical backfill completed with status: {result['status']}"
            )
            
        return result
        
    except Exception as e:
        app_logger.error(f"❌ Historical backfill failed: {str(e)}", exc_info=True)
        raise
