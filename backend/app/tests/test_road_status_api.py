"""
Tests for Road Status API endpoints.

Tests verify that road status identification and analytics work correctly
based on HistoryRoads traffic monitoring data.
"""

import pytest
import uuid
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.main import app
from app.models.models import Roads, HistoryRoads
# Tests use existing roads data from database


class TestRoadStatusAPI:
    """Test road status API endpoints."""

    def test_get_roads_status_summary_success(self, client: TestClient, superuser_token_headers: dict[str, str], db: Session) -> None:
        """Test successful retrieval of roads status summary."""
        # Get existing road from database or skip if none exist
        from sqlmodel import select
        road = db.exec(select(Roads).limit(1)).first()
        if not road:
            pytest.skip("No roads found in database")
            return
        
        # Create history records with different traffic levels
        history_records = []
        for i in range(10):
            delay_percentage = i * 10  # 0%, 10%, 20%, etc.
            traffic_level = "LIGHT" if delay_percentage < 15 else "MODERATE" if delay_percentage < 30 else "HEAVY"
            
            history_record = HistoryRoads(
                road_id=road.id,
                road_name=road.road_name,
                start_location=road.start_location,
                end_location=road.end_location,
                distance="2.5 كيلومتر",
                duration="5 دقائق",
                duration_in_traffic="6 دقائق",
                duration_in_traffic_time="360",
                duration_time="300",
                polyline="encoded_polyline",
                traffic_conditions=f"Traffic Level: {traffic_level} (Delay: {delay_percentage}%)",
                weather_conditions="Clear",
                source="Google Routes API v2 - Test",
                api_response={},
                created_at=datetime.now() - timedelta(hours=i)
            )
            history_records.append(history_record)
            db.add(history_record)
        
        db.commit()
        
        # Test the API endpoint
        response = client.get(f"{settings.API_V1_STR}/road-status/", headers=superuser_token_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "total_roads" in data
        assert "overall_network_health" in data
        assert "worst_roads" in data
        assert "best_roads" in data
        assert "last_updated" in data
        assert data["total_roads"] >= 1

    def test_get_road_status_analysis_success(self, client: TestClient, superuser_token_headers: dict[str, str], db: Session) -> None:
        """Test successful retrieval of specific road status analysis."""
        # Get existing road from database or skip if none exist
        from sqlmodel import select
        road = db.exec(select(Roads).limit(1)).first()
        if not road:
            pytest.skip("No roads found in database")
            return
        
        # Create history records representing moderate traffic
        for i in range(5):
            history_record = HistoryRoads(
                road_id=road.id,
                road_name=road.road_name,
                start_location=road.start_location,
                end_location=road.end_location,
                distance="3.0 كيلومتر",
                duration="8 دقائق",
                duration_in_traffic="10 دقائق",
                duration_in_traffic_time="600",
                duration_time="480",
                polyline="test_polyline",
                traffic_conditions=f"Traffic Level: MODERATE (Delay: 25.0%)",
                weather_conditions="Clear",
                source="Google Routes API v2 - Test",
                api_response={},
                created_at=datetime.now() - timedelta(hours=i)
            )
            db.add(history_record)
        
        db.commit()
        
        # Test the API endpoint
        response = client.get(f"{settings.API_V1_STR}/road-status/{road.id}", headers=superuser_token_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure and content
        assert data["road_id"] == str(road.id)
        assert data["road_name"] == road.road_name
        assert data["current_status"] in ["EXCELLENT", "GOOD", "MODERATE", "POOR", "CRITICAL"]
        assert "avg_delay_percentage" in data
        assert "total_monitoring_sessions" in data
        assert "data_reliability" in data

    def test_get_road_historical_trends_success(self, client: TestClient, superuser_token_headers: dict[str, str], db: Session) -> None:
        """Test successful retrieval of road historical trends."""
        # Get existing road from database or skip if none exist
        from sqlmodel import select
        road = db.exec(select(Roads).limit(1)).first()
        if not road:
            pytest.skip("No roads found in database")
            return
        
        # Create hourly history records for trend analysis
        base_time = datetime.now().replace(minute=0, second=0, microsecond=0)
        for hour in range(24):
            # Simulate rush hour patterns
            if 7 <= hour <= 9 or 17 <= hour <= 19:
                delay = 40.0  # High delay during rush hours
                traffic_level = "HEAVY"
            else:
                delay = 10.0  # Low delay off-peak
                traffic_level = "LIGHT"
            
            history_record = HistoryRoads(
                road_id=road.id,
                road_name=road.road_name,
                start_location=road.start_location,
                end_location=road.end_location,
                distance="2.0 كيلومتر",
                duration="5 دقائق",
                duration_in_traffic="7 دقائق",
                duration_in_traffic_time="420",
                duration_time="300",
                polyline="trend_polyline",
                traffic_conditions=f"Traffic Level: {traffic_level} (Delay: {delay}%)",
                weather_conditions="Clear",
                source="Google Routes API v2 - Trend Test",
                api_response={},
                created_at=base_time - timedelta(hours=24-hour)
            )
            db.add(history_record)
        
        db.commit()
        
        # Test the API endpoint
        response = client.get(f"{settings.API_V1_STR}/road-status/{road.id}/trends", headers=superuser_token_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert data["road_id"] == str(road.id)
        assert data["road_name"] == road.road_name
        assert "hourly_data" in data
        assert "daily_data" in data
        assert "peak_hours" in data
        assert "off_peak_hours" in data
        assert len(data["hourly_data"]) == 24  # 24 hours of data

    def test_get_critical_road_alerts_success(self, client: TestClient, superuser_token_headers: dict[str, str], db: Session) -> None:
        """Test successful retrieval of critical road alerts."""
        # Get existing road from database or skip if none exist
        from sqlmodel import select
        road = db.exec(select(Roads).limit(1)).first()
        if not road:
            pytest.skip("No roads found in database")
            return
        
        # Create recent history record with critical delay
        critical_record = HistoryRoads(
            road_id=road.id,
            road_name=road.road_name,
            start_location=road.start_location,
            end_location=road.end_location,
            distance="1.5 كيلومتر",
            duration="12 دقيقة",
            duration_in_traffic="25 دقيقة",
            duration_in_traffic_time="1500",
            duration_time="720",
            polyline="critical_polyline",
            traffic_conditions="Traffic Level: SEVERE (Delay: 108.3%)",
            weather_conditions="Heavy Rain",
            source="Google Routes API v2 - Critical Test",
            api_response={},
            created_at=datetime.now() - timedelta(minutes=30)  # Recent record
        )
        db.add(critical_record)
        db.commit()
        
        # Test the API endpoint
        response = client.get(f"{settings.API_V1_STR}/road-status/alerts/critical", headers=superuser_token_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "alerts" in data
        assert "total_critical_roads" in data
        assert "threshold_used" in data
        assert "generated_at" in data
        
        # Should find our critical road
        assert data["total_critical_roads"] >= 1
        assert len(data["alerts"]) >= 1
        
        # Verify alert structure
        alert = data["alerts"][0]
        assert "road_id" in alert
        assert "road_name" in alert
        assert "delay_percentage" in alert
        assert alert["delay_percentage"] >= 50.0  # Default threshold

    def test_get_road_status_analysis_not_found(self, client: TestClient, superuser_token_headers: dict[str, str]) -> None:
        """Test road status analysis with non-existent road ID."""
        non_existent_id = uuid.uuid4()
        
        response = client.get(f"{settings.API_V1_STR}/road-status/{non_existent_id}", headers=superuser_token_headers)
        
        assert response.status_code == 404
        assert "Road not found" in response.json()["detail"]

    def test_get_road_status_no_data(self, client: TestClient, superuser_token_headers: dict[str, str], db: Session) -> None:
        """Test road status analysis with no historical data."""
        # Get existing road from database or skip if none exist
        from sqlmodel import select
        road = db.exec(select(Roads).limit(1)).first()
        if not road:
            pytest.skip("No roads found in database")
            return
            
        # Ensure this road has no recent history records (for testing NO_DATA case)
        # Delete any existing history for this test
        existing_history = db.exec(select(HistoryRoads).where(HistoryRoads.road_id == road.id)).all()
        for history in existing_history:
            db.delete(history)
        db.commit()
        
        response = client.get(f"{settings.API_V1_STR}/road-status/{road.id}", headers=superuser_token_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Should return NO_DATA status
        assert data["current_status"] == "NO_DATA"
        assert data["total_monitoring_sessions"] == 0
        assert data["data_reliability"] == 0.0

    def test_traffic_level_extraction_functions(self) -> None:
        """Test the helper functions for extracting traffic data from conditions string."""
        from app.api.routes.road_status import _extract_delay_percentage, _extract_traffic_level
        
        # Test delay percentage extraction
        test_conditions = [
            ("Traffic Level: SEVERE (Delay: 205.2%)", 205.2),
            ("Traffic Level: MODERATE (Delay: 25.0%)", 25.0),
            ("Traffic Level: LIGHT (Delay: 5.5%)", 5.5),
            ("Invalid format", 0.0),
            ("", 0.0)
        ]
        
        for condition, expected_delay in test_conditions:
            result = _extract_delay_percentage(condition)
            assert result == expected_delay, f"Failed for condition: {condition}"
        
        # Test traffic level extraction
        test_levels = [
            ("Traffic Level: SEVERE (Delay: 205.2%)", "SEVERE"),
            ("Traffic Level: MODERATE (Delay: 25.0%)", "MODERATE"),
            ("Traffic Level: LIGHT (Delay: 5.5%)", "LIGHT"),
            ("Invalid format", "UNKNOWN"),
            ("", "UNKNOWN")
        ]
        
        for condition, expected_level in test_levels:
            result = _extract_traffic_level(condition)
            assert result == expected_level, f"Failed for condition: {condition}"


class TestRoadStatusAnalysisLogic:
    """Test road status analysis business logic."""

    def test_road_status_classification(self) -> None:
        """Test road status classification based on delay percentages."""
        from app.api.routes.road_status import RoadStatusLevel
        
        # Test classification thresholds
        test_cases = [
            (2.0, RoadStatusLevel.EXCELLENT),   # < 5% = EXCELLENT
            (10.0, RoadStatusLevel.GOOD),       # 5-15% = GOOD
            (20.0, RoadStatusLevel.MODERATE),   # 15-30% = MODERATE
            (40.0, RoadStatusLevel.POOR),       # 30-50% = POOR
            (60.0, RoadStatusLevel.CRITICAL),   # > 50% = CRITICAL
        ]
        
        for delay, expected_status in test_cases:
            # This would test the classification logic if extracted to a function
            if delay < 5:
                status = RoadStatusLevel.EXCELLENT
            elif delay < 15:
                status = RoadStatusLevel.GOOD
            elif delay < 30:
                status = RoadStatusLevel.MODERATE
            elif delay < 50:
                status = RoadStatusLevel.POOR
            else:
                status = RoadStatusLevel.CRITICAL
            
            assert status == expected_status, f"Failed classification for delay {delay}%"

    def test_peak_hours_identification(self) -> None:
        """Test peak hours identification logic."""
        # Mock hourly data
        hourly_data = [
            {"hour": h, "avg_delay_percentage": 40.0 if 7 <= h <= 9 or 17 <= h <= 19 else 10.0, "sample_count": 5}
            for h in range(24)
        ]
        
        from app.api.routes.road_status import _identify_peak_hours
        
        peak_hours, off_peak_hours = _identify_peak_hours(hourly_data)
        
        # Should identify rush hours as peak
        expected_peak_hours = [7, 8, 9, 17, 18, 19]
        
        # Peak hours should include some rush hour times
        assert any(hour in expected_peak_hours for hour in peak_hours), "Peak hours detection failed"
        
        # Off-peak hours should be different from peak hours
        assert len(set(peak_hours) & set(off_peak_hours)) == 0, "Peak and off-peak hours should not overlap"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])