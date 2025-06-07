"""
Test Traffic Monitoring Models

Tests for traffic monitoring database models, relationships, and data validation.
"""

import uuid
from datetime import datetime

import pytest
from sqlmodel import Session

from app.models.models import (
    GoogleMapsAPIUsage,
    Roads,
    TrafficLevel,
    TrafficMonitoring,
    TrafficMonitoringSession,
    TrafficMonitoringStatus,
)
from app.tests.fixtures.traffic_monitoring_fixtures import database_test_data


class TestTrafficMonitoringModels:
    """Test suite for traffic monitoring database models."""

    def test_traffic_level_enum_values(self):
        """Test TrafficLevel enum contains all expected values."""
        expected_levels = ["SMOOTH", "LIGHT", "MODERATE", "HEAVY", "SEVERE", "NO_DATA"]
        actual_levels = [level.value for level in TrafficLevel]
        
        assert len(actual_levels) == len(expected_levels)
        for level in expected_levels:
            assert level in actual_levels

    def test_traffic_monitoring_status_enum_values(self):
        """Test TrafficMonitoringStatus enum contains all expected values."""
        expected_statuses = ["active", "inactive", "error", "maintenance"]
        actual_statuses = [status.value for status in TrafficMonitoringStatus]
        
        assert len(actual_statuses) == len(expected_statuses)
        for status in expected_statuses:
            assert status in actual_statuses

    def test_traffic_monitoring_session_creation(self, db: Session, database_test_data):
        """Test creating a TrafficMonitoringSession with all fields."""
        session_data = database_test_data["traffic_monitoring_session"]
        
        session_obj = TrafficMonitoringSession(
            **session_data,
            status=TrafficMonitoringStatus.active,
            session_start=datetime.now(),
            session_end=datetime.now()
        )
        
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)
        
        # Verify all fields are correctly stored
        assert session_obj.id is not None
        assert session_obj.total_roads_monitored == session_data["total_roads_monitored"]
        assert session_obj.jammed_roads_count == session_data["jammed_roads_count"]
        assert session_obj.api_calls_used == session_data["api_calls_used"]
        assert session_obj.processing_strategy == session_data["processing_strategy"]
        assert session_obj.status == TrafficMonitoringStatus.active
        
        # Test JSON fields
        assert session_obj.traffic_summary == session_data["traffic_summary"]
        assert session_obj.efficiency_metrics == session_data["efficiency_metrics"]
        assert session_obj.execution_time_seconds == session_data["execution_time_seconds"]

    def test_traffic_monitoring_creation_with_road_relationship(self, db: Session):
        """Test creating TrafficMonitoring with Road relationship."""
        # Create a test road
        road = Roads(
            road_name="Test Road",
            start_location="31.9500,35.9200",
            end_location="31.9700,35.9400",
            distance="5 km",
            duration="10 mins",
            duration_in_traffic="15 mins",
            polyline="test_polyline"
        )
        db.add(road)
        db.commit()
        db.refresh(road)
        
        # Create a monitoring session
        session_obj = TrafficMonitoringSession(
            total_roads_monitored=1,
            jammed_roads_count=0,
            api_calls_used=1,
            processing_strategy="individual",
            traffic_summary={"SMOOTH": 1},
            efficiency_metrics={"test": "value"},
            status=TrafficMonitoringStatus.active,
            session_start=datetime.now()
        )
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)
        
        # Create traffic monitoring record
        traffic_record = TrafficMonitoring(
            road_id=road.id,
            monitoring_session_id=session_obj.id,
            traffic_level=TrafficLevel.smooth,
            traffic_congestion_index=0.05,
            delay_percentage=5.0,
            current_duration_minutes=12,
            baseline_duration_minutes=11,
            delay_minutes=1,
            is_jammed=False,
            departure_time=datetime.now(),
            api_response_data={"test": "data"},
            processing_strategy="individual",
            api_calls_used=1,
            confidence_score=1.0
        )
        
        db.add(traffic_record)
        db.commit()
        db.refresh(traffic_record)
        
        # Verify relationships
        assert traffic_record.road_id == road.id
        assert traffic_record.monitoring_session_id == session_obj.id
        assert traffic_record.road is not None
        assert traffic_record.road.road_name == "Test Road"
        
        # Verify traffic data
        assert traffic_record.traffic_level == TrafficLevel.smooth
        assert traffic_record.traffic_congestion_index == 0.05
        assert traffic_record.is_jammed is False
        assert traffic_record.confidence_score == 1.0

    def test_google_maps_api_usage_creation(self, db: Session, database_test_data):
        """Test creating GoogleMapsAPIUsage record."""
        usage_data = database_test_data["google_api_usage"]
        
        api_usage = GoogleMapsAPIUsage(
            **usage_data,
            request_date=datetime.now()
        )
        
        db.add(api_usage)
        db.commit()
        db.refresh(api_usage)
        
        # Verify all fields
        assert api_usage.id is not None
        assert api_usage.api_endpoint == usage_data["api_endpoint"]
        assert api_usage.request_count == usage_data["request_count"]
        assert api_usage.elements_processed == usage_data["elements_processed"]
        assert api_usage.cost_estimate == usage_data["cost_estimate"]
        assert api_usage.success_count == usage_data["success_count"]
        assert api_usage.error_count == usage_data["error_count"]
        assert api_usage.response_time_avg_ms == usage_data["response_time_avg_ms"]

    @pytest.mark.parametrize("traffic_level,expected_jammed", [
        (TrafficLevel.smooth, False),
        (TrafficLevel.light, False),
        (TrafficLevel.moderate, True),
        (TrafficLevel.heavy, True),
        (TrafficLevel.severe, True),
        (TrafficLevel.no_data, False),
    ])
    def test_traffic_level_jam_classification(self, traffic_level, expected_jammed):
        """Test that traffic levels correctly classify jam status."""
        # This tests the business logic assumption that MODERATE+ = jammed
        is_jammed = traffic_level.value in ["MODERATE", "HEAVY", "SEVERE"]
        assert is_jammed == expected_jammed

    def test_traffic_monitoring_json_fields_validation(self, db: Session):
        """Test JSON field storage and retrieval."""
        session_obj = TrafficMonitoringSession(
            total_roads_monitored=5,
            jammed_roads_count=2,
            api_calls_used=1,
            processing_strategy="matrix",
            traffic_summary={
                "SMOOTH": 2,
                "MODERATE": 1,
                "HEAVY": 1,
                "SEVERE": 1
            },
            efficiency_metrics={
                "unique_locations_found": 8,
                "matrix_elements_used": 25,
                "api_efficiency_percentage": 4.0,
                "nested_data": {
                    "level1": {
                        "level2": "deep_value"
                    }
                }
            },
            worst_jams=[
                {"road_name": "Test Road", "delay_percentage": 50.0},
                {"road_name": "Another Road", "delay_percentage": 75.0}
            ],
            status=TrafficMonitoringStatus.active,
            session_start=datetime.now()
        )
        
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)
        
        # Verify complex JSON structures are preserved
        assert session_obj.traffic_summary["SMOOTH"] == 2
        assert session_obj.efficiency_metrics["nested_data"]["level1"]["level2"] == "deep_value"
        assert len(session_obj.worst_jams) == 2
        assert session_obj.worst_jams[0]["road_name"] == "Test Road"

    def test_traffic_monitoring_constraints(self, db: Session):
        """Test model field constraints and validation."""
        # Test positive constraints
        traffic_record = TrafficMonitoring(
            monitoring_session_id=uuid.uuid4(),
            traffic_level=TrafficLevel.moderate,
            traffic_congestion_index=0.5,
            delay_percentage=50.0,
            current_duration_minutes=30,
            baseline_duration_minutes=20,
            delay_minutes=10,
            is_jammed=True,
            departure_time=datetime.now(),
            api_response_data={},
            processing_strategy="matrix",
            api_calls_used=1,
            confidence_score=0.95
        )
        
        # Should not raise validation errors
        db.add(traffic_record)
        db.commit()
        db.refresh(traffic_record)
        
        assert traffic_record.traffic_congestion_index >= 0.0
        assert traffic_record.delay_percentage >= 0.0
        assert traffic_record.current_duration_minutes >= 0
        assert traffic_record.baseline_duration_minutes >= 0
        assert traffic_record.delay_minutes >= 0
        assert traffic_record.api_calls_used >= 0
        assert 0.0 <= traffic_record.confidence_score <= 1.0

    def test_traffic_monitoring_session_error_handling(self, db: Session):
        """Test TrafficMonitoringSession with error status and message."""
        session_obj = TrafficMonitoringSession(
            total_roads_monitored=30,
            jammed_roads_count=0,
            api_calls_used=0,
            processing_strategy="error",
            traffic_summary={"ERROR": 30},
            efficiency_metrics={"error": True},
            status=TrafficMonitoringStatus.error,
            error_message="Google Maps API rate limit exceeded",
            execution_time_seconds=2.1,
            session_start=datetime.now(),
            session_end=datetime.now()
        )
        
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)
        
        assert session_obj.status == TrafficMonitoringStatus.error
        assert session_obj.error_message == "Google Maps API rate limit exceeded"
        assert session_obj.traffic_summary["ERROR"] == 30
        assert session_obj.efficiency_metrics["error"] is True

    def test_uuid_primary_keys(self, db: Session):
        """Test that all models use UUID primary keys."""
        session_obj = TrafficMonitoringSession(
            total_roads_monitored=1,
            jammed_roads_count=0,
            api_calls_used=1,
            processing_strategy="test",
            status=TrafficMonitoringStatus.active,
            session_start=datetime.now()
        )
        
        api_usage = GoogleMapsAPIUsage(
            api_endpoint="test",
            request_count=1,
            elements_processed=1,
            cost_estimate=0.01,
            request_date=datetime.now(),
            success_count=1,
            error_count=0
        )
        
        db.add(session_obj)
        db.add(api_usage)
        db.commit()
        db.refresh(session_obj)
        db.refresh(api_usage)
        
        # Verify UUIDs are generated
        assert isinstance(session_obj.id, uuid.UUID)
        assert isinstance(api_usage.id, uuid.UUID)
        
        # Verify UUIDs are unique
        assert session_obj.id != api_usage.id

    def test_model_timestamps(self, db: Session):
        """Test automatic timestamp generation."""
        before_creation = datetime.now()
        
        session_obj = TrafficMonitoringSession(
            total_roads_monitored=1,
            jammed_roads_count=0,
            api_calls_used=1,
            processing_strategy="test",
            status=TrafficMonitoringStatus.active,
            session_start=datetime.now()
        )
        
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)
        
        after_creation = datetime.now()
        
        # Verify timestamps are set
        assert session_obj.created_at is not None
        assert session_obj.updated_at is not None
        
        # Verify timestamps are reasonable
        assert before_creation <= session_obj.created_at <= after_creation
        assert before_creation <= session_obj.updated_at <= after_creation