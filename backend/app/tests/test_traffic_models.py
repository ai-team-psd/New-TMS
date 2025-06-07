"""
Tests for traffic monitoring database models with relationships and JSON fields.
"""

import pytest
import uuid
from datetime import datetime, timezone, timedelta
from sqlmodel import Session, select

from app.core.db import engine
from app.models.models import (
    Roads,
    TrafficMonitoring, 
    TrafficMonitoringSession,
    TrafficLevel,
    TrafficMonitoringStatus,
    GoogleMapsAPIUsage,
    HistoryRoads
)


class TestTrafficMonitoringModels:
    """Test traffic monitoring database models."""

    @pytest.fixture
    def db_session(self):
        """Create a database session for testing."""
        with Session(engine) as session:
            yield session
            # Cleanup is handled by conftest.py

    @pytest.fixture
    def sample_road(self, db_session):
        """Create a sample road for testing."""
        road = Roads(
            road_name="Test Highway",
            start_location="31.9500,35.9200",
            end_location="31.9700,35.9400",
            distance="2.5 km",
            duration="5 min",
            duration_in_traffic="7 min",
            duration_time="300",
            duration_in_traffic_time="420",
            polyline="test_polyline_data"
        )
        db_session.add(road)
        db_session.commit()
        db_session.refresh(road)
        return road

    @pytest.fixture
    def sample_monitoring_session(self, db_session):
        """Create a sample traffic monitoring session."""
        session_data = TrafficMonitoringSession(
            total_roads_monitored=30,
            jammed_roads_count=8,
            api_calls_used=5,
            processing_strategy="matrix",
            traffic_summary={
                "SMOOTH": 10,
                "LIGHT": 8,
                "MODERATE": 4,
                "HEAVY": 6,
                "SEVERE": 2
            },
            efficiency_metrics={
                "unique_locations_found": 25,
                "matrix_elements_used": 100,
                "api_efficiency_percentage": 16.0,
                "strategy_chosen": "matrix"
            },
            worst_jams=[
                {
                    "road_name": "King Abdullah II Street",
                    "delay_percentage": 95.5,
                    "traffic_level": "SEVERE",
                    "delay_minutes": 12
                }
            ],
            status=TrafficMonitoringStatus.active,
            execution_time_seconds=15.2,
            session_start=datetime.now(timezone.utc),
            session_end=datetime.now(timezone.utc) + timedelta(seconds=15)
        )
        db_session.add(session_data)
        db_session.commit()
        db_session.refresh(session_data)
        return session_data

    def test_traffic_monitoring_model_creation(self, db_session, sample_road, sample_monitoring_session):
        """Test creating TrafficMonitoring model with all fields."""
        traffic_data = TrafficMonitoring(
            road_id=sample_road.id,
            monitoring_session_id=sample_monitoring_session.id,
            traffic_level=TrafficLevel.heavy,
            traffic_congestion_index=0.85,
            delay_percentage=85.0,
            current_duration_minutes=8,
            baseline_duration_minutes=4,
            delay_minutes=4,
            is_jammed=True,
            departure_time=datetime.now(timezone.utc),
            api_response_data={
                "road_name": "Test Highway",
                "api_status": "OK",
                "traffic_condition": "HEAVY_TRAFFIC",
                "confidence_score": 0.95
            },
            processing_strategy="matrix",
            api_calls_used=1,
            confidence_score=0.95
        )
        
        db_session.add(traffic_data)
        db_session.commit()
        db_session.refresh(traffic_data)
        
        # Verify all fields are saved correctly
        assert traffic_data.id is not None
        assert traffic_data.road_id == sample_road.id
        assert traffic_data.traffic_level == TrafficLevel.heavy
        assert traffic_data.traffic_congestion_index == 0.85
        assert traffic_data.is_jammed is True
        assert traffic_data.api_response_data["road_name"] == "Test Highway"
        assert traffic_data.created_at is not None
        assert traffic_data.updated_at is not None

    def test_traffic_monitoring_relationships(self, db_session, sample_road, sample_monitoring_session):
        """Test relationships between TrafficMonitoring and other models."""
        traffic_data = TrafficMonitoring(
            road_id=sample_road.id,
            monitoring_session_id=sample_monitoring_session.id,
            traffic_level=TrafficLevel.moderate,
            traffic_congestion_index=0.45,
            delay_percentage=45.0,
            current_duration_minutes=6,
            baseline_duration_minutes=4,
            delay_minutes=2,
            is_jammed=True,
            departure_time=datetime.now(timezone.utc),
            api_response_data={},
            processing_strategy="individual",
            api_calls_used=1,
            confidence_score=0.85
        )
        
        db_session.add(traffic_data)
        db_session.commit()
        db_session.refresh(traffic_data)
        
        # Test road relationship
        assert traffic_data.road is not None
        assert traffic_data.road.road_name == "Test Highway"
        
        # Test that road has traffic monitoring data
        road_with_traffic = db_session.exec(
            select(Roads).where(Roads.id == sample_road.id)
        ).first()
        
        # Note: The relationship might not be loaded automatically
        # This tests the foreign key constraint works

    def test_traffic_level_enum_validation(self, db_session, sample_road, sample_monitoring_session):
        """Test TrafficLevel enum validation."""
        valid_levels = [
            TrafficLevel.smooth,
            TrafficLevel.light,
            TrafficLevel.moderate,
            TrafficLevel.heavy,
            TrafficLevel.severe,
            TrafficLevel.no_data
        ]
        
        for level in valid_levels:
            traffic_data = TrafficMonitoring(
                road_id=sample_road.id,
                monitoring_session_id=sample_monitoring_session.id,
                traffic_level=level,
                traffic_congestion_index=0.5,
                delay_percentage=50.0,
                current_duration_minutes=6,
                baseline_duration_minutes=4,
                delay_minutes=2,
                is_jammed=level in [TrafficLevel.moderate, TrafficLevel.heavy, TrafficLevel.severe],
                departure_time=datetime.now(timezone.utc),
                api_response_data={},
                processing_strategy="matrix",
                api_calls_used=1
            )
            
            db_session.add(traffic_data)
            db_session.commit()
            db_session.refresh(traffic_data)
            
            assert traffic_data.traffic_level == level

    def test_json_field_complex_data(self, db_session, sample_road, sample_monitoring_session):
        """Test JSON fields with complex nested data."""
        complex_api_data = {
            "route_details": {
                "waypoints": [
                    {"lat": 31.9500, "lng": 35.9200, "type": "origin"},
                    {"lat": 31.9600, "lng": 35.9300, "type": "intermediate"},
                    {"lat": 31.9700, "lng": 35.9400, "type": "destination"}
                ],
                "traffic_incidents": [
                    {
                        "type": "accident",
                        "severity": "major",
                        "location": {"lat": 31.9550, "lng": 35.9250},
                        "estimated_delay": 300
                    },
                    {
                        "type": "construction", 
                        "severity": "minor",
                        "location": {"lat": 31.9650, "lng": 35.9350},
                        "estimated_delay": 120
                    }
                ]
            },
            "weather_conditions": {
                "temperature": 25,
                "humidity": 60,
                "visibility": "clear",
                "precipitation": None
            },
            "api_metadata": {
                "request_timestamp": "2024-01-15T10:30:00Z",
                "response_time_ms": 150,
                "api_version": "v2",
                "rate_limit_remaining": 4995
            }
        }
        
        traffic_data = TrafficMonitoring(
            road_id=sample_road.id,
            monitoring_session_id=sample_monitoring_session.id,
            traffic_level=TrafficLevel.heavy,
            traffic_congestion_index=0.75,
            delay_percentage=75.0,
            current_duration_minutes=10,
            baseline_duration_minutes=6,
            delay_minutes=4,
            is_jammed=True,
            departure_time=datetime.now(timezone.utc),
            api_response_data=complex_api_data,
            processing_strategy="matrix",
            api_calls_used=1,
            confidence_score=0.9
        )
        
        db_session.add(traffic_data)
        db_session.commit()
        db_session.refresh(traffic_data)
        
        # Verify complex JSON data is preserved
        saved_data = traffic_data.api_response_data
        assert saved_data["route_details"]["waypoints"][0]["lat"] == 31.9500
        assert len(saved_data["route_details"]["traffic_incidents"]) == 2
        assert saved_data["weather_conditions"]["temperature"] == 25
        assert saved_data["api_metadata"]["api_version"] == "v2"

    def test_traffic_monitoring_session_json_fields(self, db_session):
        """Test TrafficMonitoringSession with complex JSON fields."""
        complex_traffic_summary = {
            "SMOOTH": 12,
            "LIGHT": 8, 
            "MODERATE": 6,
            "HEAVY": 3,
            "SEVERE": 1,
            "NO_DATA": 0,
            "details": {
                "peak_hours": ["08:00-09:00", "17:00-18:00"],
                "average_delay": 15.5,
                "worst_corridor": "Airport Highway"
            }
        }
        
        complex_efficiency_metrics = {
            "unique_locations_found": 25,
            "matrix_elements_used": 150,
            "api_efficiency_percentage": 24.0,
            "strategy_chosen": "hybrid",
            "optimization_details": {
                "matrix_calls": 3,
                "individual_calls": 5,
                "cost_savings": 65.2,
                "time_savings_seconds": 12.5
            }
        }
        
        complex_worst_jams = [
            {
                "road_name": "King Abdullah II Street",
                "delay_percentage": 125.5,
                "traffic_level": "SEVERE",
                "delay_minutes": 15,
                "affected_segments": ["Downtown", "Business District"],
                "incident_reports": [
                    {"type": "accident", "lanes_blocked": 2},
                    {"type": "construction", "duration_hours": 4}
                ]
            },
            {
                "road_name": "Mecca Street", 
                "delay_percentage": 85.0,
                "traffic_level": "HEAVY",
                "delay_minutes": 8,
                "affected_segments": ["Commercial Area"],
                "incident_reports": []
            }
        ]
        
        session_data = TrafficMonitoringSession(
            total_roads_monitored=30,
            jammed_roads_count=10,
            api_calls_used=8,
            processing_strategy="hybrid",
            traffic_summary=complex_traffic_summary,
            efficiency_metrics=complex_efficiency_metrics,
            worst_jams=complex_worst_jams,
            status=TrafficMonitoringStatus.active,
            execution_time_seconds=22.8,
            session_start=datetime.now(timezone.utc),
            session_end=datetime.now(timezone.utc) + timedelta(seconds=23)
        )
        
        db_session.add(session_data)
        db_session.commit()
        db_session.refresh(session_data)
        
        # Verify complex JSON fields are preserved
        assert session_data.traffic_summary["details"]["peak_hours"][0] == "08:00-09:00"
        assert session_data.efficiency_metrics["optimization_details"]["cost_savings"] == 65.2
        assert len(session_data.worst_jams) == 2
        assert session_data.worst_jams[0]["incident_reports"][0]["type"] == "accident"

    def test_cascade_delete_relationships(self, db_session, sample_road):
        """Test cascade delete behavior (if implemented)."""
        # Create monitoring session
        session_data = TrafficMonitoringSession(
            total_roads_monitored=1,
            jammed_roads_count=1,
            api_calls_used=1,
            processing_strategy="test",
            status=TrafficMonitoringStatus.active,
            execution_time_seconds=1.0,
            session_start=datetime.now(timezone.utc),
            session_end=datetime.now(timezone.utc)
        )
        db_session.add(session_data)
        db_session.commit()
        db_session.refresh(session_data)
        
        # Create traffic monitoring record
        traffic_data = TrafficMonitoring(
            road_id=sample_road.id,
            monitoring_session_id=session_data.id,
            traffic_level=TrafficLevel.smooth,
            traffic_congestion_index=0.05,
            delay_percentage=5.0,
            current_duration_minutes=4,
            baseline_duration_minutes=4,
            delay_minutes=0,
            is_jammed=False,
            departure_time=datetime.now(timezone.utc),
            api_response_data={},
            processing_strategy="test",
            api_calls_used=1
        )
        db_session.add(traffic_data)
        db_session.commit()
        
        # Verify records exist
        assert db_session.exec(select(TrafficMonitoring).where(
            TrafficMonitoring.road_id == sample_road.id
        )).first() is not None
        
        # Note: Actual cascade delete testing would require proper foreign key constraints

    def test_indexing_and_queries(self, db_session, sample_road, sample_monitoring_session):
        """Test database indexing and query performance."""
        # Create multiple traffic records
        traffic_records = []
        for i in range(10):
            traffic_data = TrafficMonitoring(
                road_id=sample_road.id,
                monitoring_session_id=sample_monitoring_session.id,
                traffic_level=TrafficLevel.moderate,
                traffic_congestion_index=0.3 + (i * 0.05),
                delay_percentage=30.0 + (i * 5),
                current_duration_minutes=5 + i,
                baseline_duration_minutes=4,
                delay_minutes=1 + i,
                is_jammed=i > 5,
                departure_time=datetime.now(timezone.utc) - timedelta(minutes=i),
                api_response_data={"sequence": i},
                processing_strategy="matrix",
                api_calls_used=1
            )
            traffic_records.append(traffic_data)
        
        db_session.add_all(traffic_records)
        db_session.commit()
        
        # Test indexed queries
        # Query by road_id (should be indexed)
        road_traffic = db_session.exec(
            select(TrafficMonitoring).where(TrafficMonitoring.road_id == sample_road.id)
        ).all()
        assert len(road_traffic) == 10
        
        # Query by is_jammed (should be indexed)
        jammed_traffic = db_session.exec(
            select(TrafficMonitoring).where(TrafficMonitoring.is_jammed == True)
        ).all()
        assert len(jammed_traffic) == 4  # Records where i > 5
        
        # Query by traffic_level (should be indexed)
        moderate_traffic = db_session.exec(
            select(TrafficMonitoring).where(TrafficMonitoring.traffic_level == TrafficLevel.moderate)
        ).all()
        assert len(moderate_traffic) == 10
        
        # Query by monitoring_session_id (should be indexed)
        session_traffic = db_session.exec(
            select(TrafficMonitoring).where(
                TrafficMonitoring.monitoring_session_id == sample_monitoring_session.id
            )
        ).all()
        assert len(session_traffic) == 10

    def test_data_constraints_and_validation(self, db_session, sample_road, sample_monitoring_session):
        """Test data constraints and validation."""
        # Test valid TCI range
        valid_traffic = TrafficMonitoring(
            road_id=sample_road.id,
            monitoring_session_id=sample_monitoring_session.id,
            traffic_level=TrafficLevel.heavy,
            traffic_congestion_index=0.85,  # Valid range
            delay_percentage=85.0,
            current_duration_minutes=8,
            baseline_duration_minutes=4,
            delay_minutes=4,
            is_jammed=True,
            departure_time=datetime.now(timezone.utc),
            api_response_data={},
            processing_strategy="matrix",
            api_calls_used=1
        )
        
        db_session.add(valid_traffic)
        db_session.commit()
        db_session.refresh(valid_traffic)
        
        assert valid_traffic.traffic_congestion_index == 0.85

    def test_timestamp_auto_generation(self, db_session, sample_road, sample_monitoring_session):
        """Test automatic timestamp generation."""
        before_creation = datetime.now(timezone.utc)
        
        traffic_data = TrafficMonitoring(
            road_id=sample_road.id,
            monitoring_session_id=sample_monitoring_session.id,
            traffic_level=TrafficLevel.light,
            traffic_congestion_index=0.15,
            delay_percentage=15.0,
            current_duration_minutes=5,
            baseline_duration_minutes=4,
            delay_minutes=1,
            is_jammed=False,
            departure_time=datetime.now(timezone.utc),
            api_response_data={},
            processing_strategy="matrix",
            api_calls_used=1
        )
        
        db_session.add(traffic_data)
        db_session.commit()
        db_session.refresh(traffic_data)
        
        after_creation = datetime.now(timezone.utc)
        
        # Verify timestamps are auto-generated and reasonable
        assert traffic_data.created_at is not None
        assert traffic_data.updated_at is not None
        assert before_creation <= traffic_data.created_at <= after_creation
        assert before_creation <= traffic_data.updated_at <= after_creation

    def test_uuid_generation(self, db_session, sample_road, sample_monitoring_session):
        """Test UUID primary key generation."""
        traffic_data = TrafficMonitoring(
            road_id=sample_road.id,
            monitoring_session_id=sample_monitoring_session.id,
            traffic_level=TrafficLevel.smooth,
            traffic_congestion_index=0.02,
            delay_percentage=2.0,
            current_duration_minutes=4,
            baseline_duration_minutes=4,
            delay_minutes=0,
            is_jammed=False,
            departure_time=datetime.now(timezone.utc),
            api_response_data={},
            processing_strategy="matrix",
            api_calls_used=1
        )
        
        # ID should be None before saving
        assert traffic_data.id is None
        
        db_session.add(traffic_data)
        db_session.commit()
        db_session.refresh(traffic_data)
        
        # ID should be auto-generated UUID after saving
        assert traffic_data.id is not None
        assert isinstance(traffic_data.id, uuid.UUID)
        assert str(traffic_data.id) != "00000000-0000-0000-0000-000000000000"