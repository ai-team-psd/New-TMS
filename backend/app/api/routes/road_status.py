"""
Road Status Analysis API Endpoints.

This module provides comprehensive road status identification and analytics
based on HistoryRoads traffic monitoring data.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlmodel import func, select, and_, or_

from app.api.deps import CurrentUser, SessionDep
from app.models.models import Roads, HistoryRoads
from app.request_api import TrafficLevel

router = APIRouter(prefix="/road-status", tags=["road-status"])


# Road Status Models
from sqlmodel import SQLModel
from enum import Enum


class RoadStatusLevel(str, Enum):
    """Road status classification based on historical traffic data."""
    EXCELLENT = "EXCELLENT"      # Consistently smooth traffic (0-5% avg delay)
    GOOD = "GOOD"               # Mostly light traffic (5-15% avg delay) 
    MODERATE = "MODERATE"       # Regular moderate traffic (15-30% avg delay)
    POOR = "POOR"              # Frequent heavy traffic (30-50% avg delay)
    CRITICAL = "CRITICAL"       # Severe congestion issues (>50% avg delay)
    NO_DATA = "NO_DATA"        # Insufficient data for analysis


class RoadStatusAnalysis(SQLModel):
    """Comprehensive road status analysis model."""
    road_id: UUID
    road_name: str
    current_status: RoadStatusLevel
    avg_delay_percentage: float
    total_monitoring_sessions: int
    
    # Traffic level distribution (last 24 hours)
    smooth_percentage: float
    light_percentage: float
    moderate_percentage: float
    heavy_percentage: float
    severe_percentage: float
    
    # Peak hours analysis
    peak_morning_delay: float
    peak_evening_delay: float
    off_peak_delay: float
    
    # Trend analysis
    trend_direction: str  # "IMPROVING", "STABLE", "WORSENING"
    trend_percentage: float
    
    # Recent status
    last_update: datetime
    current_traffic_level: str
    current_delay: float
    
    # Reliability metrics
    data_reliability: float  # Percentage of successful monitoring
    monitoring_coverage: int  # Hours with data in last 24h


class RoadStatusSummary(SQLModel):
    """Summary of all roads status for dashboard."""
    total_roads: int
    excellent_roads: int
    good_roads: int
    moderate_roads: int
    poor_roads: int
    critical_roads: int
    no_data_roads: int
    
    overall_network_health: float
    worst_roads: List[Dict[str, Any]]
    best_roads: List[Dict[str, Any]]
    
    last_updated: datetime


class RoadHistoricalTrend(SQLModel):
    """Historical trend data for road status over time."""
    road_id: UUID
    road_name: str
    hourly_data: List[Dict[str, Any]]  # 24 hours of data
    daily_data: List[Dict[str, Any]]   # 7 days of data
    peak_hours: List[int]  # Hours with highest congestion
    off_peak_hours: List[int]  # Hours with lowest congestion


@router.get("/", response_model=RoadStatusSummary)
def get_roads_status_summary(
    session: SessionDep,
    current_user: CurrentUser,
    hours: int = Query(default=24, description="Hours to analyze (default: 24)")
) -> Any:
    """Get comprehensive status summary for all roads."""
    
    # Time range for analysis
    time_threshold = datetime.now() - timedelta(hours=hours)
    
    # Get all roads
    roads_query = select(Roads)
    roads = session.exec(roads_query).all()
    
    if not roads:
        raise HTTPException(status_code=404, detail="No roads found")
    
    # Initialize counters
    status_counts = {
        "excellent": 0,
        "good": 0, 
        "moderate": 0,
        "poor": 0,
        "critical": 0,
        "no_data": 0
    }
    
    road_analyses = []
    
    for road in roads:
        analysis = _analyze_road_status(session, road, time_threshold)
        road_analyses.append(analysis)
        
        # Count status levels
        if analysis.current_status == RoadStatusLevel.EXCELLENT:
            status_counts["excellent"] += 1
        elif analysis.current_status == RoadStatusLevel.GOOD:
            status_counts["good"] += 1
        elif analysis.current_status == RoadStatusLevel.MODERATE:
            status_counts["moderate"] += 1
        elif analysis.current_status == RoadStatusLevel.POOR:
            status_counts["poor"] += 1
        elif analysis.current_status == RoadStatusLevel.CRITICAL:
            status_counts["critical"] += 1
        else:
            status_counts["no_data"] += 1
    
    # Calculate overall network health (0-100%)
    total_with_data = len(roads) - status_counts["no_data"]
    if total_with_data > 0:
        network_health = (
            (status_counts["excellent"] * 100 + 
             status_counts["good"] * 80 + 
             status_counts["moderate"] * 60 + 
             status_counts["poor"] * 40 + 
             status_counts["critical"] * 20) / (total_with_data * 100)
        ) * 100
    else:
        network_health = 0.0
    
    # Find worst and best roads
    roads_with_data = [r for r in road_analyses if r.current_status != RoadStatusLevel.NO_DATA]
    
    worst_roads = sorted(
        roads_with_data, 
        key=lambda x: x.avg_delay_percentage, 
        reverse=True
    )[:5]
    
    best_roads = sorted(
        roads_with_data,
        key=lambda x: x.avg_delay_percentage
    )[:5]
    
    return RoadStatusSummary(
        total_roads=len(roads),
        excellent_roads=status_counts["excellent"],
        good_roads=status_counts["good"],
        moderate_roads=status_counts["moderate"],
        poor_roads=status_counts["poor"],
        critical_roads=status_counts["critical"],
        no_data_roads=status_counts["no_data"],
        overall_network_health=round(network_health, 1),
        worst_roads=[
            {
                "road_id": str(r.road_id),
                "road_name": r.road_name,
                "avg_delay_percentage": r.avg_delay_percentage,
                "status": r.current_status
            } for r in worst_roads
        ],
        best_roads=[
            {
                "road_id": str(r.road_id),
                "road_name": r.road_name,
                "avg_delay_percentage": r.avg_delay_percentage,
                "status": r.current_status
            } for r in best_roads
        ],
        last_updated=datetime.now()
    )


@router.get("/{road_id}", response_model=RoadStatusAnalysis)
def get_road_status_analysis(
    road_id: UUID,
    session: SessionDep,
    current_user: CurrentUser,
    hours: int = Query(default=24, description="Hours to analyze (default: 24)")
) -> Any:
    """Get detailed status analysis for a specific road."""
    
    # Get road
    road = session.get(Roads, road_id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    
    # Time range for analysis
    time_threshold = datetime.now() - timedelta(hours=hours)
    
    # Perform analysis
    analysis = _analyze_road_status(session, road, time_threshold)
    
    return analysis


@router.get("/{road_id}/trends", response_model=RoadHistoricalTrend)
def get_road_historical_trends(
    road_id: UUID,
    session: SessionDep,
    current_user: CurrentUser,
    days: int = Query(default=7, description="Days of historical data (default: 7)")
) -> Any:
    """Get historical traffic trends for a specific road."""
    
    # Get road
    road = session.get(Roads, road_id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    
    # Time range for analysis
    start_time = datetime.now() - timedelta(days=days)
    
    # Get historical data
    history_query = select(HistoryRoads).where(
        and_(
            HistoryRoads.road_id == road_id,
            HistoryRoads.created_at >= start_time
        )
    ).order_by(HistoryRoads.created_at)
    
    history_records = session.exec(history_query).all()
    
    if not history_records:
        raise HTTPException(status_code=404, detail="No historical data found for this road")
    
    # Process hourly data (last 24 hours)
    hourly_data = _process_hourly_trends(history_records, hours=24)
    
    # Process daily data
    daily_data = _process_daily_trends(history_records, days=days)
    
    # Identify peak and off-peak hours
    peak_hours, off_peak_hours = _identify_peak_hours(hourly_data)
    
    return RoadHistoricalTrend(
        road_id=road_id,
        road_name=road.road_name,
        hourly_data=hourly_data,
        daily_data=daily_data,
        peak_hours=peak_hours,
        off_peak_hours=off_peak_hours
    )


@router.get("/alerts/critical")
def get_critical_road_alerts(
    session: SessionDep,
    current_user: CurrentUser,
    delay_threshold: float = Query(default=50.0, description="Minimum delay percentage for critical alert")
) -> Any:
    """Get alerts for roads with critical traffic conditions."""
    
    # Time range (last 2 hours for real-time alerts)
    time_threshold = datetime.now() - timedelta(hours=2)
    
    # Query for recent critical traffic conditions
    critical_query = select(HistoryRoads).where(
        HistoryRoads.created_at >= time_threshold
    ).order_by(HistoryRoads.created_at.desc())
    
    recent_records = session.exec(critical_query).all()
    
    critical_alerts = []
    
    for record in recent_records:
        # Extract delay percentage from traffic_conditions
        delay_percentage = _extract_delay_percentage(record.traffic_conditions)
        
        if delay_percentage >= delay_threshold:
            critical_alerts.append({
                "road_id": str(record.road_id),
                "road_name": record.road_name,
                "delay_percentage": delay_percentage,
                "traffic_level": _extract_traffic_level(record.traffic_conditions),
                "detection_time": record.created_at,
                "duration_in_traffic": record.duration_in_traffic,
                "location": {
                    "start": record.start_location,
                    "end": record.end_location
                }
            })
    
    # Remove duplicates (keep latest for each road)
    unique_alerts = {}
    for alert in critical_alerts:
        road_id = alert["road_id"]
        if road_id not in unique_alerts or alert["detection_time"] > unique_alerts[road_id]["detection_time"]:
            unique_alerts[road_id] = alert
    
    return {
        "alerts": list(unique_alerts.values()),
        "total_critical_roads": len(unique_alerts),
        "threshold_used": delay_threshold,
        "time_range_hours": 2,
        "generated_at": datetime.now()
    }


def _analyze_road_status(session: SessionDep, road: Roads, time_threshold: datetime) -> RoadStatusAnalysis:
    """Analyze road status based on historical traffic data."""
    
    # Get historical data for the road
    history_query = select(HistoryRoads).where(
        and_(
            HistoryRoads.road_id == road.id,
            HistoryRoads.created_at >= time_threshold
        )
    ).order_by(HistoryRoads.created_at.desc())
    
    history_records = session.exec(history_query).all()
    
    if not history_records:
        return RoadStatusAnalysis(
            road_id=road.id,
            road_name=road.road_name,
            current_status=RoadStatusLevel.NO_DATA,
            avg_delay_percentage=0.0,
            total_monitoring_sessions=0,
            smooth_percentage=0.0,
            light_percentage=0.0,
            moderate_percentage=0.0,
            heavy_percentage=0.0,
            severe_percentage=0.0,
            peak_morning_delay=0.0,
            peak_evening_delay=0.0,
            off_peak_delay=0.0,
            trend_direction="STABLE",
            trend_percentage=0.0,
            last_update=datetime.now(),
            current_traffic_level="NO_DATA",
            current_delay=0.0,
            data_reliability=0.0,
            monitoring_coverage=0
        )
    
    # Extract delay percentages and traffic levels
    delays = []
    traffic_levels = {"SMOOTH": 0, "LIGHT": 0, "MODERATE": 0, "HEAVY": 0, "SEVERE": 0}
    
    for record in history_records:
        delay = _extract_delay_percentage(record.traffic_conditions)
        delays.append(delay)
        
        traffic_level = _extract_traffic_level(record.traffic_conditions)
        if traffic_level in traffic_levels:
            traffic_levels[traffic_level] += 1
    
    # Calculate statistics
    avg_delay = sum(delays) / len(delays) if delays else 0.0
    total_sessions = len(history_records)
    
    # Calculate traffic level percentages
    if total_sessions > 0:
        smooth_pct = (traffic_levels["SMOOTH"] / total_sessions) * 100
        light_pct = (traffic_levels["LIGHT"] / total_sessions) * 100
        moderate_pct = (traffic_levels["MODERATE"] / total_sessions) * 100
        heavy_pct = (traffic_levels["HEAVY"] / total_sessions) * 100
        severe_pct = (traffic_levels["SEVERE"] / total_sessions) * 100
    else:
        smooth_pct = light_pct = moderate_pct = heavy_pct = severe_pct = 0.0
    
    # Determine road status based on average delay
    if avg_delay < 5:
        status = RoadStatusLevel.EXCELLENT
    elif avg_delay < 15:
        status = RoadStatusLevel.GOOD
    elif avg_delay < 30:
        status = RoadStatusLevel.MODERATE
    elif avg_delay < 50:
        status = RoadStatusLevel.POOR
    else:
        status = RoadStatusLevel.CRITICAL
    
    # Calculate peak hours analysis
    morning_delays = [delays[i] for i, record in enumerate(history_records) 
                     if 7 <= record.created_at.hour <= 9]
    evening_delays = [delays[i] for i, record in enumerate(history_records) 
                     if 17 <= record.created_at.hour <= 19]
    off_peak_delays = [delays[i] for i, record in enumerate(history_records) 
                      if not (7 <= record.created_at.hour <= 9 or 17 <= record.created_at.hour <= 19)]
    
    peak_morning_delay = sum(morning_delays) / len(morning_delays) if morning_delays else 0.0
    peak_evening_delay = sum(evening_delays) / len(evening_delays) if evening_delays else 0.0
    off_peak_delay = sum(off_peak_delays) / len(off_peak_delays) if off_peak_delays else 0.0
    
    # Calculate trend (compare first half vs second half of data)
    if len(delays) >= 10:
        mid_point = len(delays) // 2
        first_half_avg = sum(delays[:mid_point]) / mid_point
        second_half_avg = sum(delays[mid_point:]) / (len(delays) - mid_point)
        
        trend_change = ((second_half_avg - first_half_avg) / first_half_avg * 100) if first_half_avg > 0 else 0
        
        if trend_change > 10:
            trend_direction = "WORSENING"
        elif trend_change < -10:
            trend_direction = "IMPROVING"
        else:
            trend_direction = "STABLE"
        
        trend_percentage = abs(trend_change)
    else:
        trend_direction = "STABLE"
        trend_percentage = 0.0
    
    # Current status (most recent record)
    latest_record = history_records[0]
    current_delay = _extract_delay_percentage(latest_record.traffic_conditions)
    current_traffic_level = _extract_traffic_level(latest_record.traffic_conditions)
    
    # Data reliability (assuming 24 hours = 1440 minutes, monitoring every minute)
    hours_in_period = (datetime.now() - time_threshold).total_seconds() / 3600
    expected_records = hours_in_period * 60  # Expected records if monitoring every minute
    data_reliability = min(100.0, (total_sessions / expected_records * 100)) if expected_records > 0 else 0.0
    
    # Monitoring coverage (unique hours with data)
    unique_hours = len(set(record.created_at.hour for record in history_records))
    
    return RoadStatusAnalysis(
        road_id=road.id,
        road_name=road.road_name,
        current_status=status,
        avg_delay_percentage=round(avg_delay, 1),
        total_monitoring_sessions=total_sessions,
        smooth_percentage=round(smooth_pct, 1),
        light_percentage=round(light_pct, 1),
        moderate_percentage=round(moderate_pct, 1),
        heavy_percentage=round(heavy_pct, 1),
        severe_percentage=round(severe_pct, 1),
        peak_morning_delay=round(peak_morning_delay, 1),
        peak_evening_delay=round(peak_evening_delay, 1),
        off_peak_delay=round(off_peak_delay, 1),
        trend_direction=trend_direction,
        trend_percentage=round(trend_percentage, 1),
        last_update=latest_record.created_at,
        current_traffic_level=current_traffic_level,
        current_delay=round(current_delay, 1),
        data_reliability=round(data_reliability, 1),
        monitoring_coverage=unique_hours
    )


def _extract_delay_percentage(traffic_conditions: str) -> float:
    """Extract delay percentage from traffic_conditions string."""
    try:
        # Expected format: "Traffic Level: SEVERE (Delay: 205.2%)"
        if "Delay: " in traffic_conditions and "%" in traffic_conditions:
            start = traffic_conditions.find("Delay: ") + 7
            end = traffic_conditions.find("%", start)
            delay_str = traffic_conditions[start:end]
            return float(delay_str)
    except (ValueError, AttributeError):
        pass
    
    return 0.0


def _extract_traffic_level(traffic_conditions: str) -> str:
    """Extract traffic level from traffic_conditions string."""
    try:
        # Expected format: "Traffic Level: SEVERE (Delay: 205.2%)"
        if "Traffic Level: " in traffic_conditions:
            start = traffic_conditions.find("Traffic Level: ") + 15
            end = traffic_conditions.find(" ", start)
            if end == -1:
                end = traffic_conditions.find("(", start)
            if end == -1:
                end = len(traffic_conditions)
            return traffic_conditions[start:end].strip()
    except (ValueError, AttributeError):
        pass
    
    return "UNKNOWN"


def _process_hourly_trends(history_records: List[HistoryRoads], hours: int = 24) -> List[Dict[str, Any]]:
    """Process historical data into hourly trends."""
    hourly_data = []
    
    # Group by hour
    hour_groups = {}
    for record in history_records:
        hour = record.created_at.hour
        if hour not in hour_groups:
            hour_groups[hour] = []
        hour_groups[hour].append(record)
    
    # Calculate hourly averages
    for hour in range(24):
        if hour in hour_groups:
            records = hour_groups[hour]
            delays = [_extract_delay_percentage(r.traffic_conditions) for r in records]
            avg_delay = sum(delays) / len(delays) if delays else 0.0
            
            # Determine predominant traffic level
            levels = [_extract_traffic_level(r.traffic_conditions) for r in records]
            level_counts = {}
            for level in levels:
                level_counts[level] = level_counts.get(level, 0) + 1
            
            predominant_level = max(level_counts.items(), key=lambda x: x[1])[0] if level_counts else "NO_DATA"
            
            hourly_data.append({
                "hour": hour,
                "avg_delay_percentage": round(avg_delay, 1),
                "traffic_level": predominant_level,
                "sample_count": len(records),
                "last_update": max(r.created_at for r in records)
            })
        else:
            hourly_data.append({
                "hour": hour,
                "avg_delay_percentage": 0.0,
                "traffic_level": "NO_DATA",
                "sample_count": 0,
                "last_update": None
            })
    
    return hourly_data


def _process_daily_trends(history_records: List[HistoryRoads], days: int = 7) -> List[Dict[str, Any]]:
    """Process historical data into daily trends."""
    daily_data = []
    
    # Group by date
    date_groups = {}
    for record in history_records:
        date = record.created_at.date()
        if date not in date_groups:
            date_groups[date] = []
        date_groups[date].append(record)
    
    # Calculate daily averages
    for date, records in date_groups.items():
        delays = [_extract_delay_percentage(r.traffic_conditions) for r in records]
        avg_delay = sum(delays) / len(delays) if delays else 0.0
        
        # Traffic level distribution
        levels = [_extract_traffic_level(r.traffic_conditions) for r in records]
        level_counts = {"SMOOTH": 0, "LIGHT": 0, "MODERATE": 0, "HEAVY": 0, "SEVERE": 0}
        for level in levels:
            if level in level_counts:
                level_counts[level] += 1
        
        daily_data.append({
            "date": date.isoformat(),
            "avg_delay_percentage": round(avg_delay, 1),
            "total_records": len(records),
            "traffic_distribution": level_counts,
            "worst_delay": max(delays) if delays else 0.0,
            "best_delay": min(delays) if delays else 0.0
        })
    
    return sorted(daily_data, key=lambda x: x["date"])


def _identify_peak_hours(hourly_data: List[Dict[str, Any]]) -> tuple[List[int], List[int]]:
    """Identify peak and off-peak hours based on average delays."""
    # Sort hours by delay
    sorted_hours = sorted(hourly_data, key=lambda x: x["avg_delay_percentage"], reverse=True)
    
    # Top 25% are peak hours, bottom 25% are off-peak
    total_hours = len([h for h in sorted_hours if h["sample_count"] > 0])
    
    if total_hours == 0:
        return [], []
    
    peak_count = max(1, total_hours // 4)
    off_peak_count = max(1, total_hours // 4)
    
    peak_hours = [h["hour"] for h in sorted_hours[:peak_count] if h["sample_count"] > 0]
    off_peak_hours = [h["hour"] for h in sorted_hours[-off_peak_count:] if h["sample_count"] > 0]
    
    return sorted(peak_hours), sorted(off_peak_hours)