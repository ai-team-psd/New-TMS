"""
Traffic Monitoring API Routes

This module provides REST API endpoints for the traffic monitoring system,
including real-time traffic jam detection and historical analytics.
"""

from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, func, select

from app.api.deps import CurrentUser, SessionDep
from app.core.logger import app_logger as logger
from app.models.models import (
    GoogleMapsAPIUsage,
    GoogleMapsAPIUsagePublic,
    GoogleMapsAPIUsagePublics,
    Roads,
    TrafficAnalytics,
    TrafficDashboard,
    TrafficLevel,
    TrafficMonitoring,
    TrafficMonitoringPublic,
    TrafficMonitoringPublics,
    TrafficMonitoringSession,
    TrafficMonitoringSessionPublic,
    TrafficMonitoringSessionPublics,
    TrafficMonitoringStatus,
)
from app.new_api_request import SAMPLE_AMMAN_ROADS, traffic_monitor
from app.tasks import get_traffic_monitoring_statistics, monitor_amman_traffic

router = APIRouter(prefix="/traffic-monitoring", tags=["traffic-monitoring"])


@router.get("/dashboard", response_model=TrafficDashboard)
def get_traffic_dashboard(
    *,
    session: SessionDep,
    current_user: CurrentUser,
) -> TrafficDashboard:
    """
    Get traffic monitoring dashboard with real-time statistics.
    
    Returns comprehensive traffic overview including current conditions,
    API usage, and system health metrics.
    """
    try:
        # Get latest monitoring session
        latest_session = session.exec(
            select(TrafficMonitoringSession)
            .order_by(TrafficMonitoringSession.session_start.desc())
            .limit(1)
        ).first()
        
        # Get today's traffic data
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Count jammed roads today
        jammed_roads_today = session.exec(
            select(func.count(TrafficMonitoring.id))
            .where(
                TrafficMonitoring.created_at >= today,
                TrafficMonitoring.is_jammed == True
            )
        ).one()
        
        # Get API usage statistics
        monthly_api_usage = session.exec(
            select(func.sum(GoogleMapsAPIUsage.request_count))
            .where(GoogleMapsAPIUsage.request_date >= datetime.now().replace(day=1))
        ).one() or 0
        
        # Get worst jams from latest session
        worst_jams = latest_session.worst_jams if latest_session else []
        
        # Calculate citywide average delay
        avg_delay = session.exec(
            select(func.avg(TrafficMonitoring.delay_percentage))
            .where(TrafficMonitoring.created_at >= today)
        ).one() or 0.0
        
        # Get roads needing attention (consistently jammed)
        roads_needing_attention = session.exec(
            select(
                TrafficMonitoring.road_id,
                func.count(TrafficMonitoring.id).label("jam_count"),
                func.avg(TrafficMonitoring.delay_percentage).label("avg_delay")
            )
            .where(
                TrafficMonitoring.created_at >= today - timedelta(days=7),
                TrafficMonitoring.is_jammed == True
            )
            .group_by(TrafficMonitoring.road_id)
            .having(func.count(TrafficMonitoring.id) > 5)
            .order_by(func.avg(TrafficMonitoring.delay_percentage).desc())
            .limit(5)
        ).all()
        
        # Build roads needing attention with names
        attention_roads = []
        for road_stat in roads_needing_attention:
            if road_stat.road_id:
                road = session.get(Roads, road_stat.road_id)
                if road:
                    attention_roads.append({
                        "road_name": road.road_name,
                        "jam_count": road_stat.jam_count,
                        "avg_delay": round(road_stat.avg_delay, 1)
                    })
        
        # Calculate system health
        recent_sessions = session.exec(
            select(TrafficMonitoringSession)
            .where(TrafficMonitoringSession.session_start >= today - timedelta(hours=24))
        ).all()
        
        successful_sessions = len([s for s in recent_sessions if s.status == TrafficMonitoringStatus.active])
        total_sessions = len(recent_sessions)
        system_health = "Healthy" if total_sessions == 0 else (
            "Healthy" if successful_sessions / total_sessions > 0.9 else
            "Warning" if successful_sessions / total_sessions > 0.7 else "Critical"
        )
        
        dashboard = TrafficDashboard(
            timestamp=datetime.now(),
            total_roads_monitored=latest_session.total_roads_monitored if latest_session else 0,
            jammed_roads_count=latest_session.jammed_roads_count if latest_session else 0,
            traffic_summary=latest_session.traffic_summary if latest_session else {},
            worst_jams=worst_jams,
            api_usage_today=session.exec(
                select(func.sum(GoogleMapsAPIUsage.request_count))
                .where(GoogleMapsAPIUsage.request_date >= today)
            ).one() or 0,
            api_usage_monthly=monthly_api_usage,
            free_tier_usage_percentage=round((monthly_api_usage / 5000) * 100, 2),
            system_health=system_health,
            last_monitoring_session=latest_session.session_start if latest_session else None,
            average_delay_citywide=round(avg_delay, 1),
            roads_needing_attention=attention_roads
        )
        
        return dashboard
        
    except Exception as e:
        logger.error(f"Failed to get traffic dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve traffic dashboard")


@router.get("/sessions", response_model=TrafficMonitoringSessionPublics)
def get_traffic_monitoring_sessions(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 20,
) -> TrafficMonitoringSessionPublics:
    """
    Get traffic monitoring sessions with pagination.
    
    Returns list of monitoring sessions ordered by most recent first.
    """
    try:
        # Get total count
        count_statement = select(func.count()).select_from(TrafficMonitoringSession)
        count = session.exec(count_statement).one()
        
        # Get sessions with pagination
        statement = (
            select(TrafficMonitoringSession)
            .order_by(TrafficMonitoringSession.session_start.desc())
            .offset(skip)
            .limit(limit)
        )
        sessions = session.exec(statement).all()
        
        return TrafficMonitoringSessionPublics(data=sessions, count=count)
        
    except Exception as e:
        logger.error(f"Failed to get traffic monitoring sessions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve monitoring sessions")


@router.get("/sessions/{session_id}", response_model=TrafficMonitoringSessionPublic)
def get_traffic_monitoring_session(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    session_id: str,
) -> TrafficMonitoringSessionPublic:
    """
    Get specific traffic monitoring session by ID.
    """
    try:
        monitoring_session = session.get(TrafficMonitoringSession, session_id)
        if not monitoring_session:
            raise HTTPException(status_code=404, detail="Monitoring session not found")
        
        return monitoring_session
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get traffic monitoring session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve monitoring session")


@router.get("/sessions/{session_id}/roads", response_model=TrafficMonitoringPublics)
def get_session_road_data(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    session_id: str,
    skip: int = 0,
    limit: int = 50,
) -> TrafficMonitoringPublics:
    """
    Get road traffic data for a specific monitoring session.
    """
    try:
        # Verify session exists
        monitoring_session = session.get(TrafficMonitoringSession, session_id)
        if not monitoring_session:
            raise HTTPException(status_code=404, detail="Monitoring session not found")
        
        # Get total count
        count_statement = select(func.count()).select_from(TrafficMonitoring).where(
            TrafficMonitoring.monitoring_session_id == session_id
        )
        count = session.exec(count_statement).one()
        
        # Get road data with pagination
        statement = (
            select(TrafficMonitoring)
            .where(TrafficMonitoring.monitoring_session_id == session_id)
            .order_by(TrafficMonitoring.delay_percentage.desc())
            .offset(skip)
            .limit(limit)
        )
        road_data = session.exec(statement).all()
        
        return TrafficMonitoringPublics(data=road_data, count=count)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get road data for session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve road data")


@router.post("/monitor/manual")
def trigger_manual_monitoring(
    *,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Manually trigger traffic monitoring (for testing and on-demand monitoring).
    
    Note: Use sparingly to avoid exceeding API limits.
    """
    try:
        # Check recent monitoring to prevent abuse
        recent_threshold = datetime.now() - timedelta(minutes=5)
        recent_session = session.exec(
            select(TrafficMonitoringSession)
            .where(TrafficMonitoringSession.session_start >= recent_threshold)
            .order_by(TrafficMonitoringSession.session_start.desc())
            .limit(1)
        ).first()
        
        if recent_session:
            raise HTTPException(
                status_code=429,
                detail="Manual monitoring triggered too recently. Please wait at least 5 minutes between manual triggers."
            )
        
        # Run traffic monitoring
        monitor_amman_traffic()
        
        # Get the latest session created
        latest_session = session.exec(
            select(TrafficMonitoringSession)
            .order_by(TrafficMonitoringSession.session_start.desc())
            .limit(1)
        ).first()
        
        return {
            "success": True,
            "message": "Traffic monitoring completed successfully",
            "session_id": str(latest_session.id) if latest_session else None,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Manual traffic monitoring failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Manual monitoring failed: {str(e)}")


@router.get("/analytics", response_model=TrafficAnalytics)
def get_traffic_analytics(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    days: int = 7,
) -> TrafficAnalytics:
    """
    Get traffic analytics for specified time period.
    
    Args:
        days: Number of days to analyze (default: 7, max: 30)
    """
    try:
        if days > 30:
            days = 30
        
        period_start = datetime.now() - timedelta(days=days)
        period_end = datetime.now()
        
        # Get monitoring sessions in period
        sessions = session.exec(
            select(TrafficMonitoringSession)
            .where(TrafficMonitoringSession.session_start >= period_start)
            .order_by(TrafficMonitoringSession.session_start.desc())
        ).all()
        
        # Calculate statistics
        total_sessions = len(sessions)
        avg_jammed_roads = sum(s.jammed_roads_count for s in sessions) / total_sessions if total_sessions > 0 else 0
        
        # Find peak jam times
        hourly_jams = {}
        for session_data in sessions:
            hour = session_data.session_start.hour
            hourly_jams[hour] = hourly_jams.get(hour, 0) + session_data.jammed_roads_count
        
        peak_jam_hour = max(hourly_jams, key=hourly_jams.get) if hourly_jams else 0
        peak_jam_time = f"{peak_jam_hour:02d}:00"
        
        # Get most congested roads
        road_congestion = session.exec(
            select(
                TrafficMonitoring.road_id,
                func.count(TrafficMonitoring.id).label("jam_count"),
                func.avg(TrafficMonitoring.delay_percentage).label("avg_delay")
            )
            .where(
                TrafficMonitoring.created_at >= period_start,
                TrafficMonitoring.is_jammed == True
            )
            .group_by(TrafficMonitoring.road_id)
            .order_by(func.count(TrafficMonitoring.id).desc())
            .limit(10)
        ).all()
        
        most_congested = []
        for road_stat in road_congestion:
            if road_stat.road_id:
                road = session.get(Roads, road_stat.road_id)
                if road:
                    most_congested.append({
                        "road_name": road.road_name,
                        "jam_count": road_stat.jam_count,
                        "avg_delay": round(road_stat.avg_delay, 1)
                    })
        
        # Traffic patterns
        traffic_patterns = {
            "peak_hours": list(sorted(hourly_jams.keys(), key=lambda h: hourly_jams[h], reverse=True)[:3]),
            "hourly_distribution": hourly_jams
        }
        
        # Congestion trends (daily)
        daily_trends = []
        for i in range(days):
            day = period_start + timedelta(days=i)
            day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            day_sessions = [s for s in sessions if day_start <= s.session_start < day_end]
            avg_jams = sum(s.jammed_roads_count for s in day_sessions) / len(day_sessions) if day_sessions else 0
            
            daily_trends.append({
                "date": day.strftime("%Y-%m-%d"),
                "average_jammed_roads": round(avg_jams, 1),
                "session_count": len(day_sessions)
            })
        
        # API efficiency metrics
        total_api_calls = sum(s.api_calls_used for s in sessions)
        total_roads_monitored = sum(s.total_roads_monitored for s in sessions)
        api_efficiency = total_roads_monitored / total_api_calls if total_api_calls > 0 else 0
        
        analytics = TrafficAnalytics(
            period_start=period_start,
            period_end=period_end,
            total_monitoring_sessions=total_sessions,
            average_jammed_roads=round(avg_jammed_roads, 1),
            peak_jam_time=peak_jam_time,
            most_congested_roads=most_congested,
            traffic_patterns=traffic_patterns,
            congestion_trends=daily_trends,
            api_efficiency_metrics={
                "total_api_calls": total_api_calls,
                "total_roads_monitored": total_roads_monitored,
                "efficiency_ratio": round(api_efficiency, 2),
                "avg_calls_per_session": round(total_api_calls / total_sessions, 2) if total_sessions > 0 else 0
            }
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Failed to get traffic analytics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve traffic analytics")


@router.get("/api-usage", response_model=GoogleMapsAPIUsagePublics)
def get_api_usage_statistics(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 20,
) -> GoogleMapsAPIUsagePublics:
    """
    Get Google Maps API usage statistics.
    """
    try:
        # Get total count
        count_statement = select(func.count()).select_from(GoogleMapsAPIUsage)
        count = session.exec(count_statement).one()
        
        # Get usage records with pagination
        statement = (
            select(GoogleMapsAPIUsage)
            .order_by(GoogleMapsAPIUsage.request_date.desc())
            .offset(skip)
            .limit(limit)
        )
        usage_records = session.exec(statement).all()
        
        return GoogleMapsAPIUsagePublics(data=usage_records, count=count)
        
    except Exception as e:
        logger.error(f"Failed to get API usage statistics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve API usage statistics")


@router.get("/statistics")
def get_comprehensive_statistics(
    *,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Get comprehensive traffic monitoring statistics using the background task function.
    """
    try:
        return get_traffic_monitoring_statistics()
        
    except Exception as e:
        logger.error(f"Failed to get comprehensive statistics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve comprehensive statistics")


@router.get("/levels/{level}", response_model=TrafficMonitoringPublics)
def get_roads_by_traffic_level(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    level: TrafficLevel,
    hours: int = 24,
    skip: int = 0,
    limit: int = 50,
) -> TrafficMonitoringPublics:
    """
    Get roads filtered by traffic level within specified time period.
    
    Args:
        level: Traffic level to filter by (SMOOTH, LIGHT, MODERATE, HEAVY, SEVERE, NO_DATA)
        hours: Hours to look back (default: 24)
    """
    try:
        time_threshold = datetime.now() - timedelta(hours=hours)
        
        # Get total count
        count_statement = select(func.count()).select_from(TrafficMonitoring).where(
            TrafficMonitoring.traffic_level == level,
            TrafficMonitoring.created_at >= time_threshold
        )
        count = session.exec(count_statement).one()
        
        # Get records with pagination
        statement = (
            select(TrafficMonitoring)
            .where(
                TrafficMonitoring.traffic_level == level,
                TrafficMonitoring.created_at >= time_threshold
            )
            .order_by(TrafficMonitoring.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        records = session.exec(statement).all()
        
        return TrafficMonitoringPublics(data=records, count=count)
        
    except Exception as e:
        logger.error(f"Failed to get roads by traffic level {level}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve roads with traffic level {level}")


@router.get("/test-config")
def test_traffic_monitoring_config(
    *,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Test traffic monitoring configuration and API connectivity.
    
    Returns configuration status and sample data structure.
    """
    try:
        # Test configuration
        from app.core.config import settings
        
        config_status = {
            "google_maps_api_key_configured": bool(settings.GOOGLE_MAPS_API_KEY and settings.GOOGLE_MAPS_API_KEY != "changethis"),
            "api_key_preview": f"{settings.GOOGLE_MAPS_API_KEY[:10]}..." if settings.GOOGLE_MAPS_API_KEY else "Not configured",
            "sample_roads_count": len(SAMPLE_AMMAN_ROADS),
            "api_endpoint": traffic_monitor.base_url,
            "max_elements_per_request": traffic_monitor.max_elements_per_request
        }
        
        # Sample road structure
        sample_road = SAMPLE_AMMAN_ROADS[0] if SAMPLE_AMMAN_ROADS else {}
        
        return {
            "configuration": config_status,
            "sample_road_structure": sample_road,
            "traffic_level_classifications": {
                "SMOOTH": "0-10% delay",
                "LIGHT": "10-30% delay",
                "MODERATE": "30-60% delay",
                "HEAVY": "60-100% delay",
                "SEVERE": ">100% delay",
                "NO_DATA": "No traffic data available"
            },
            "monitoring_schedule": "Every 10 minutes between 7:00 AM and 9:00 PM",
            "api_limits": {
                "monthly_free_tier": 5000,
                "estimated_monthly_usage": "~240 calls (4.8% of free tier)"
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to test traffic monitoring config: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to test configuration")