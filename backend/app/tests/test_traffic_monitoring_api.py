"""
Test Traffic Monitoring API Integration

Tests for Google Maps API integration, TCI calculations, and traffic monitoring logic.
"""

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi import HTTPException

from app.new_api_request import TrafficMonitoringAPI, traffic_monitor
from app.tests.fixtures.traffic_monitoring_fixtures import (
    MOCK_MATRIX_RESPONSE_HEAVY_TRAFFIC,
    MOCK_MATRIX_RESPONSE_SUCCESS,
    SAMPLE_ROADS_DATA,
)


class TestTrafficMonitoringAPI:
    """Test suite for TrafficMonitoringAPI class."""

    def test_traffic_monitoring_api_initialization(self):
        """Test TrafficMonitoringAPI initializes with correct configuration."""
        api = TrafficMonitoringAPI()
        
        assert api.base_url == "https://routes.googleapis.com/directions/v2:computeRouteMatrix"
        assert api.timeout == 30.0
        assert api.max_elements_per_request == 625
        assert api.api_key is not None
        assert "X-Goog-Api-Key" in api.headers
        assert "X-Goog-FieldMask" in api.headers

    def test_parse_coordinates_valid(self):
        """Test coordinate parsing with valid inputs."""
        api = TrafficMonitoringAPI()
        
        valid_coords = [
            ("31.9500,35.9200", {"latitude": 31.95, "longitude": 35.92}),
            ("32.0569,35.8469", {"latitude": 32.0569, "longitude": 35.8469}),
            ("31.7200, 35.9900", {"latitude": 31.72, "longitude": 35.99}),  # With spaces
        ]
        
        for coord_str, expected in valid_coords:
            result = api._parse_coordinates(coord_str)
            assert result["latitude"] == expected["latitude"]
            assert result["longitude"] == expected["longitude"]

    def test_parse_coordinates_invalid(self):
        """Test coordinate parsing with invalid inputs."""
        api = TrafficMonitoringAPI()
        
        invalid_coords = [
            "invalid,coords",
            "31.9500",
            "31.9500,",
            ",35.9200",
            "not_a_coordinate"
        ]
        
        for invalid_coord in invalid_coords:
            with pytest.raises(ValueError):
                api._parse_coordinates(invalid_coord)

    def test_analyze_locations_matrix_strategy(self):
        """Test location analysis chooses matrix strategy for efficient cases."""
        api = TrafficMonitoringAPI()
        roads = SAMPLE_ROADS_DATA[:5]  # Small dataset
        
        origins, destinations, strategy = api._analyze_locations(roads)
        
        assert len(origins) <= 25
        assert len(destinations) <= 25
        assert len(origins) * len(destinations) <= api.max_elements_per_request
        # Should choose matrix for small datasets
        assert strategy == "matrix"

    def test_analyze_locations_individual_strategy(self):
        """Test location analysis chooses individual strategy for large datasets."""
        api = TrafficMonitoringAPI()
        
        # Create a large dataset that would exceed matrix limits
        large_roads = []
        for i in range(30):
            large_roads.append({
                "name": f"Road {i}",
                "start": f"31.{9500 + i},35.{9200 + i}",
                "end": f"31.{9600 + i},35.{9300 + i}"
            })
        
        origins, destinations, strategy = api._analyze_locations(large_roads)
        
        # Should choose individual strategy for large datasets
        elements_needed = len(set(origins)) * len(set(destinations))
        if elements_needed > api.max_elements_per_request:
            assert strategy == "individual"

    @pytest.mark.parametrize("duration,static_duration,expected_tci,expected_level,expected_jammed", [
        ("900s", "900s", 0.0, "SMOOTH", False),     # No delay
        ("990s", "900s", 0.1, "LIGHT", False),     # 10% delay
        ("1170s", "900s", 0.3, "LIGHT", False),    # 30% delay (boundary)
        ("1350s", "900s", 0.5, "MODERATE", True),  # 50% delay
        ("1800s", "900s", 1.0, "HEAVY", True),     # 100% delay
        ("2250s", "900s", 1.5, "SEVERE", True),    # 150% delay
    ])
    def test_calculate_road_traffic_metrics(self, duration, static_duration, expected_tci, expected_level, expected_jammed):
        """Test TCI calculation and traffic level classification."""
        api = TrafficMonitoringAPI()
        
        road = {"name": "Test Road", "start": "31.9500,35.9200", "end": "31.9700,35.9400"}
        element = {
            "duration": duration,
            "staticDuration": static_duration,
            "status": {"code": "OK"},
            "condition": "ROUTE_EXISTS"
        }
        
        result = api._calculate_road_traffic_metrics(road, element, 0)
        
        assert abs(result["traffic_congestion_index"] - expected_tci) < 0.01
        assert result["traffic_level"] == expected_level
        assert result["is_jammed"] == expected_jammed
        assert result["confidence_score"] == 1.0

    def test_calculate_road_traffic_metrics_no_baseline(self):
        """Test TCI calculation when baseline duration is zero."""
        api = TrafficMonitoringAPI()
        
        road = {"name": "Test Road", "start": "31.9500,35.9200", "end": "31.9700,35.9400"}
        element = {
            "duration": "1200s",
            "staticDuration": "0s",  # Zero baseline
            "status": {"code": "OK"},
            "condition": "ROUTE_EXISTS"
        }
        
        result = api._calculate_road_traffic_metrics(road, element, 0)
        
        assert result["traffic_congestion_index"] == 0.0
        assert result["delay_percentage"] == 0.0
        assert result["is_jammed"] is False

    def test_calculate_traffic_summary(self):
        """Test traffic summary calculation."""
        api = TrafficMonitoringAPI()
        
        roads_analysis = [
            {"traffic_level": "SMOOTH"},
            {"traffic_level": "SMOOTH"},
            {"traffic_level": "LIGHT"},
            {"traffic_level": "MODERATE"},
            {"traffic_level": "HEAVY"},
            {"traffic_level": "SEVERE"},
            {"traffic_level": "NO_DATA"}
        ]
        
        summary = api._calculate_traffic_summary(roads_analysis)
        
        assert summary["SMOOTH"] == 2
        assert summary["LIGHT"] == 1
        assert summary["MODERATE"] == 1
        assert summary["HEAVY"] == 1
        assert summary["SEVERE"] == 1
        assert summary["NO_DATA"] == 1

    def test_identify_worst_jams(self):
        """Test identification of worst traffic jams."""
        api = TrafficMonitoringAPI()
        
        roads_analysis = [
            {"road_name": "Road A", "is_jammed": True, "delay_percentage": 75.0, "traffic_level": "SEVERE", "delay_minutes": 15, "current_duration_minutes": 35},
            {"road_name": "Road B", "is_jammed": True, "delay_percentage": 50.0, "traffic_level": "MODERATE", "delay_minutes": 10, "current_duration_minutes": 30},
            {"road_name": "Road C", "is_jammed": False, "delay_percentage": 5.0, "traffic_level": "SMOOTH", "delay_minutes": 1, "current_duration_minutes": 20},
            {"road_name": "Road D", "is_jammed": True, "delay_percentage": 25.0, "traffic_level": "LIGHT", "delay_minutes": 5, "current_duration_minutes": 25},
        ]
        
        worst_jams = api._identify_worst_jams(roads_analysis, top_n=2)
        
        assert len(worst_jams) == 2
        assert worst_jams[0]["road_name"] == "Road A"  # Highest delay
        assert worst_jams[0]["delay_percentage"] == 75.0
        assert worst_jams[1]["road_name"] == "Road B"  # Second highest delay
        assert worst_jams[1]["delay_percentage"] == 50.0

    def test_calculate_efficiency_metrics_matrix(self):
        """Test efficiency metrics calculation for matrix strategy."""
        api = TrafficMonitoringAPI()
        
        origins = ["loc1", "loc2", "loc3"]
        destinations = ["dest1", "dest2", "dest3", "dest4"]
        api_calls_used = 1
        strategy = "matrix"
        
        metrics = api._calculate_efficiency_metrics(origins, destinations, api_calls_used, strategy)
        
        assert metrics["unique_locations_found"] == 5  # 3 + 4 - 2 duplicates (if any)
        assert metrics["matrix_elements_used"] == 12  # 3 * 4
        assert metrics["strategy_chosen"] == "matrix"
        assert metrics["api_calls_per_road"] == round(1 / 30, 2)

    def test_calculate_efficiency_metrics_individual(self):
        """Test efficiency metrics calculation for individual strategy."""
        api = TrafficMonitoringAPI()
        
        origins = ["loc1", "loc2"]
        destinations = ["dest1", "dest2"]
        api_calls_used = 30
        strategy = "individual"
        
        metrics = api._calculate_efficiency_metrics(origins, destinations, api_calls_used, strategy)
        
        assert metrics["unique_locations_found"] == 4
        assert metrics["matrix_elements_used"] == 30  # Same as API calls for individual
        assert metrics["strategy_chosen"] == "individual"
        assert metrics["api_calls_per_road"] == 1.0

    def test_create_no_data_road_analysis(self):
        """Test creation of no-data road analysis structure."""
        api = TrafficMonitoringAPI()
        
        road = {"name": "Test Road", "start": "31.9500,35.9200", "end": "31.9700,35.9400"}
        
        result = api._create_no_data_road_analysis(road, 5)
        
        assert result["road_name"] == "Test Road"
        assert result["road_index"] == 5
        assert result["traffic_level"] == "NO_DATA"
        assert result["traffic_congestion_index"] == 0.0
        assert result["is_jammed"] is False
        assert result["confidence_score"] == 0.0

    @patch('app.new_api_request.httpx.AsyncClient')
    @pytest.mark.asyncio
    async def test_monitor_with_matrix_approach_success(self, mock_client):
        """Test successful matrix approach monitoring."""
        # Setup mock
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = MOCK_MATRIX_RESPONSE_SUCCESS
        
        mock_client_instance = AsyncMock()
        mock_client_instance.post.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_client_instance
        
        api = TrafficMonitoringAPI()
        origins = ["31.9500,35.9200"]
        destinations = ["31.9700,35.9400"]
        
        response, api_calls = await api._monitor_with_matrix_approach(origins, destinations)
        
        assert api_calls == 1
        assert response == MOCK_MATRIX_RESPONSE_SUCCESS
        mock_client_instance.post.assert_called_once()

    @patch('app.new_api_request.httpx.AsyncClient')
    @pytest.mark.asyncio
    async def test_monitor_with_matrix_approach_error(self, mock_client):
        """Test matrix approach with API error."""
        # Setup mock for error response
        mock_response = AsyncMock()
        mock_response.status_code = 400
        mock_response.text = "Invalid request"
        
        mock_client_instance = AsyncMock()
        mock_client_instance.post.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_client_instance
        
        api = TrafficMonitoringAPI()
        origins = ["31.9500,35.9200"]
        destinations = ["31.9700,35.9400"]
        
        with pytest.raises(HTTPException) as exc_info:
            await api._monitor_with_matrix_approach(origins, destinations)
        
        assert exc_info.value.status_code == 400

    @patch('app.new_api_request.httpx.AsyncClient')
    @patch('app.new_api_request.asyncio.sleep', new_callable=AsyncMock)
    @pytest.mark.asyncio
    async def test_monitor_with_individual_approach_success(self, mock_sleep, mock_client):
        """Test successful individual approach monitoring."""
        # Setup mock
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = MOCK_MATRIX_RESPONSE_SUCCESS
        
        mock_client_instance = AsyncMock()
        mock_client_instance.post.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_client_instance
        
        api = TrafficMonitoringAPI()
        roads = SAMPLE_ROADS_DATA[:2]  # Test with 2 roads
        
        responses, api_calls = await api._monitor_with_individual_approach(roads)
        
        assert api_calls == 2
        assert len(responses) == 2
        assert all("road_name" in response for response in responses)
        
        # Verify rate limiting delays were called
        assert mock_sleep.call_count >= 1

    @patch('app.new_api_request.TrafficMonitoringAPI._monitor_with_matrix_approach')
    @pytest.mark.asyncio
    async def test_monitor_30_roads_efficiently_success(self, mock_matrix_monitor):
        """Test complete 30-roads monitoring with successful result."""
        # Setup mock
        mock_matrix_monitor.return_value = (MOCK_MATRIX_RESPONSE_SUCCESS, 1)
        
        api = TrafficMonitoringAPI()
        roads = SAMPLE_ROADS_DATA[:5]
        
        result = await api.monitor_30_roads_efficiently(roads)
        
        # Verify result structure
        assert "timestamp" in result
        assert "monitoring_session_id" in result
        assert result["total_roads"] == 5
        assert "jammed_roads" in result
        assert "api_calls_used" in result
        assert result["processing_strategy"] == "matrix"
        assert "execution_time_seconds" in result
        assert "traffic_summary" in result
        assert "roads_analysis" in result
        assert "worst_jams" in result
        assert "efficiency_metrics" in result

    @patch('app.new_api_request.TrafficMonitoringAPI._monitor_with_matrix_approach')
    @pytest.mark.asyncio
    async def test_monitor_30_roads_efficiently_error_handling(self, mock_matrix_monitor):
        """Test 30-roads monitoring with error handling."""
        # Setup mock to raise exception
        mock_matrix_monitor.side_effect = Exception("API connection failed")
        
        api = TrafficMonitoringAPI()
        roads = SAMPLE_ROADS_DATA[:5]
        
        result = await api.monitor_30_roads_efficiently(roads)
        
        # Verify error response structure
        assert "error" in result
        assert result["total_roads"] == 5
        assert result["jammed_roads"] == 0
        assert result["api_calls_used"] == 0
        assert result["processing_strategy"] == "error"
        assert "execution_time_seconds" in result

    @pytest.mark.asyncio
    async def test_get_route_matrix_for_traffic_jams_validation(self):
        """Test input validation for route matrix API."""
        api = TrafficMonitoringAPI()
        
        # Test with too many origins
        many_origins = [f"31.{9500 + i},35.{9200 + i}" for i in range(26)]
        destinations = ["31.9700,35.9400"]
        
        with pytest.raises(ValueError, match="Maximum 25 origins"):
            await api.get_route_matrix_for_traffic_jams(many_origins, destinations)
        
        # Test with too many destinations
        origins = ["31.9500,35.9200"]
        many_destinations = [f"31.{9700 + i},35.{9400 + i}" for i in range(26)]
        
        with pytest.raises(ValueError, match="Maximum 25.*destinations"):
            await api.get_route_matrix_for_traffic_jams(origins, many_destinations)

    def test_global_traffic_monitor_instance(self):
        """Test that global traffic_monitor instance is properly initialized."""
        assert traffic_monitor is not None
        assert isinstance(traffic_monitor, TrafficMonitoringAPI)
        assert traffic_monitor.base_url == "https://routes.googleapis.com/directions/v2:computeRouteMatrix"

    @pytest.mark.parametrize("element_data,expected_minutes", [
        ({"duration": "1200s", "staticDuration": "900s"}, {"current": 20, "baseline": 15, "delay": 5}),
        ({"duration": "3600s", "staticDuration": "1800s"}, {"current": 60, "baseline": 30, "delay": 30}),
        ({"duration": "60s", "staticDuration": "60s"}, {"current": 1, "baseline": 1, "delay": 0}),
    ])
    def test_duration_parsing_and_conversion(self, element_data, expected_minutes):
        """Test duration parsing from API response to minutes."""
        api = TrafficMonitoringAPI()
        
        road = {"name": "Test Road", "start": "31.9500,35.9200", "end": "31.9700,35.9400"}
        element = {
            **element_data,
            "status": {"code": "OK"},
            "condition": "ROUTE_EXISTS"
        }
        
        result = api._calculate_road_traffic_metrics(road, element, 0)
        
        assert result["current_duration_minutes"] == expected_minutes["current"]
        assert result["baseline_duration_minutes"] == expected_minutes["baseline"]
        assert result["delay_minutes"] == expected_minutes["delay"]

    def test_analyze_matrix_response_with_mapping(self):
        """Test matrix response analysis with coordinate mapping."""
        api = TrafficMonitoringAPI()
        
        roads = [
            {"name": "Road 1", "start": "31.9500,35.9200", "end": "31.9700,35.9400"},
            {"name": "Road 2", "start": "31.9600,35.9300", "end": "31.9800,35.9500"}
        ]
        
        origins = ["31.9500,35.9200", "31.9600,35.9300"]
        destinations = ["31.9700,35.9400", "31.9800,35.9500"]
        
        api_response = {
            "elements": [
                MOCK_MATRIX_RESPONSE_SUCCESS["elements"][0],  # Road 1 -> Road 1
                {"originIndex": 0, "destinationIndex": 1, "status": {"code": "OK"}, "duration": "1500s", "staticDuration": "1000s", "condition": "ROUTE_EXISTS"},
                {"originIndex": 1, "destinationIndex": 0, "status": {"code": "OK"}, "duration": "1400s", "staticDuration": "1100s", "condition": "ROUTE_EXISTS"},
                {"originIndex": 1, "destinationIndex": 1, "status": {"code": "OK"}, "duration": "1100s", "staticDuration": "1000s", "condition": "ROUTE_EXISTS"}  # Road 2 -> Road 2
            ]
        }
        
        results = api._analyze_matrix_response(api_response, roads, origins, destinations)
        
        assert len(results) == 2
        assert results[0]["road_name"] == "Road 1"
        assert results[1]["road_name"] == "Road 2"
        assert all("traffic_level" in result for result in results)
        assert all("traffic_congestion_index" in result for result in results)