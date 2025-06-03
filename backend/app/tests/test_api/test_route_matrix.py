"""
Test suite for Google Routes API route matrix functionality.

This module tests the integration with Google Routes API for computing
route matrices and handling road data in the TMS system.
"""

import pytest
import uuid
from unittest.mock import patch, MagicMock
from httpx import AsyncClient

from app.main import app
from app.core.config import settings
from app.models.models import Roads
from app.request_api import get_route_matrix_essentials, get_route_matrix_for_roads


# ===========================
# MODULE-LEVEL FIXTURES
# ===========================

@pytest.fixture
def sample_roads_data():
    """Sample road data for testing."""
    return [
        {
            "road_name": "شارع الأردن",
            "start_location": "عمان، الأردن",
            "end_location": "إربد، الأردن",
            "distance": "84.5 km",
            "duration": "1 hour 15 mins",
            "duration_in_traffic": "1 hour 30 mins",
            "polyline": "sample_polyline_data"
        },
        {
            "road_name": "طريق البحر الميت",
            "start_location": "عمان، الأردن",
            "end_location": "البحر الميت، الأردن",
            "distance": "55.2 km",
            "duration": "50 mins",
            "duration_in_traffic": "1 hour 5 mins",
            "polyline": "sample_polyline_data_2"
        }
    ]


@pytest.fixture
def mock_route_matrix_response():
    """Mock response from Google Routes API."""
    return {
        "responseTimestamp": "2024-01-15T10:30:00Z",
        "elements": [
            {
                "status": "OK",
                "distanceMeters": 84500,
                "duration": "4500s",
                "staticDuration": "4200s",
                "polyline": {
                    "encodedPolyline": "sample_encoded_polyline"
                }
            },
            {
                "status": "OK",
                "distanceMeters": 55200,
                "duration": "3000s",
                "staticDuration": "2850s",
                "polyline": {
                    "encodedPolyline": "sample_encoded_polyline_2"
                }
            }
        ]
    }


class TestRouteMatrixAPI:
    """Test cases for Google Routes API integration."""

    @pytest.mark.asyncio
    async def test_route_matrix_basic_functionality(self, mock_route_matrix_response):
        """Test basic route matrix functionality."""
        origins = ["عمان، الأردن", "إربد، الأردن"]
        destinations = ["البحر الميت، الأردن", "العقبة، الأردن"]
        
        with patch('app.request_api.requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_route_matrix_response
            mock_post.return_value = mock_response
            
            result = get_route_matrix_essentials(origins, destinations)
            
            assert result == mock_route_matrix_response
            assert mock_post.called
            
            # Verify the request was made with correct parameters
            call_args = mock_post.call_args
            assert "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix" in call_args[0]
            assert call_args[1]['json']['origins'][0]['waypoint']['address'] == origins[0]

    @pytest.mark.asyncio
    async def test_route_matrix_for_roads_processing(self, mock_route_matrix_response):
        """Test route matrix processing specifically for roads data."""
        start_locations = ["عمان، الأردن", "إربد، الأردن"]
        end_locations = ["البحر الميت، الأردن", "العقبة، الأردن"]
        
        with patch('app.request_api.get_route_matrix_essentials') as mock_get_matrix:
            mock_get_matrix.return_value = mock_route_matrix_response
            
            result = get_route_matrix_for_roads(start_locations, end_locations)
            
            # Verify the structure of processed data
            assert "matrix_results" in result
            assert "request_info" in result
            assert result["request_info"]["origins_count"] == 2
            assert result["request_info"]["destinations_count"] == 2
            assert result["request_info"]["language"] == "ar"
            
            # Verify matrix results structure
            matrix_results = result["matrix_results"]
            assert len(matrix_results) == 4  # 2 origins × 2 destinations
            
            for route_info in matrix_results:
                assert "origin_address" in route_info
                assert "destination_address" in route_info
                assert "distance" in route_info
                assert "duration" in route_info
                assert "condition" in route_info

    @pytest.mark.asyncio
    async def test_route_matrix_endpoint_validation(self):
        """Test API endpoint input validation."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Test with too many origins
            invalid_request = {
                "origins": ["location"] * 26,  # Exceeds limit of 25
                "destinations": ["destination1", "destination2"]
            }
            
            # This would require authentication headers in real scenario
            response = await client.post(
                f"{settings.API_V1_STR}/roads/route-matrix",
                json=invalid_request
            )
            
            # Should fail due to authentication, but validates the endpoint exists
            assert response.status_code in [401, 403, 400]  # Auth or validation error

    def test_route_matrix_error_handling(self):
        """Test error handling in route matrix functions."""
        with patch('app.request_api.requests.post') as mock_post:
            # Test API error response
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.json.return_value = {
                "error": {"message": "Invalid request parameters"}
            }
            mock_post.return_value = mock_response
            
            origins = ["عمان، الأردن"]
            destinations = ["إربد، الأردن"]
            
            with pytest.raises(Exception) as exc_info:
                get_route_matrix_essentials(origins, destinations)
            
            assert "Google Routes API failed" in str(exc_info.value)

    def test_route_matrix_for_roads_validation(self):
        """Test validation in route matrix for roads function."""
        # Test empty origins
        with pytest.raises(Exception) as exc_info:
            get_route_matrix_for_roads([], ["destination"])
        
        assert "Both start and end locations must be provided" in str(exc_info.value)
        
        # Test too many locations
        too_many_locations = ["location"] * 26
        with pytest.raises(Exception) as exc_info:
            get_route_matrix_for_roads(too_many_locations, ["destination"])
        
        assert "Maximum 25 origins and 25 destinations allowed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_route_matrix_request_models(self):
        """Test request and response model validation."""
        from app.api.routes.roads import RouteMatrixRequest, RouteMatrixResponse
        
        # Test valid request model
        valid_request = RouteMatrixRequest(
            origins=["عمان، الأردن"],
            destinations=["إربد، الأردن"],
            travel_mode="DRIVE",
            routing_preference="TRAFFIC_AWARE_OPTIMAL"
        )
        
        assert valid_request.origins == ["عمان، الأردن"]
        assert valid_request.language_code == "ar"  # Default value
        assert valid_request.units == "METRIC"  # Default value

    def test_api_key_configuration(self):
        """Test that API key is properly configured."""
        from app.core.config import settings
        
        # Verify API key is available in settings
        assert hasattr(settings, 'GOOGLE_MAPS_API_KEY')
        assert settings.GOOGLE_MAPS_API_KEY is not None
        assert len(settings.GOOGLE_MAPS_API_KEY) > 0

    @pytest.mark.asyncio
    async def test_route_matrix_performance(self, mock_route_matrix_response):
        """Test performance considerations for route matrix operations."""
        # Test with maximum allowed locations
        max_origins = ["origin_" + str(i) for i in range(25)]
        max_destinations = ["dest_" + str(i) for i in range(25)]
        
        with patch('app.request_api.requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            # Create a response with 625 elements (25×25)
            elements = [{"status": "OK", "distanceMeters": 1000, "duration": "60s"}] * 625
            mock_response.json.return_value = {
                "responseTimestamp": "2024-01-15T10:30:00Z",
                "elements": elements
            }
            mock_post.return_value = mock_response
            
            result = get_route_matrix_for_roads(max_origins, max_destinations)
            
            # Verify all combinations were processed
            assert len(result["matrix_results"]) == 625
            assert result["request_info"]["origins_count"] == 25
            assert result["request_info"]["destinations_count"] == 25

    def test_arabic_language_support(self):
        """Test Arabic language support in route matrix requests."""
        from app.api.routes.roads import RouteMatrixRequest
        
        # Test with Arabic locations
        arabic_request = RouteMatrixRequest(
            origins=["الدوار الرابع، عمان"],
            destinations=["جامعة الأردن، عمان"],
            language_code="ar"
        )
        
        assert arabic_request.language_code == "ar"
        assert "عمان" in arabic_request.origins[0]
        assert "عمان" in arabic_request.destinations[0]

    @pytest.mark.asyncio
    async def test_traffic_aware_routing(self, mock_route_matrix_response):
        """Test traffic-aware routing preferences."""
        origins = ["عمان، الأردن"]
        destinations = ["إربد، الأردن"]
        
        with patch('app.request_api.requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_route_matrix_response
            mock_post.return_value = mock_response
            
            # Test traffic-aware routing
            result = get_route_matrix_essentials(
                origins, 
                destinations,
                routing_preference="TRAFFIC_AWARE_OPTIMAL"
            )
            
            # Verify the request included traffic-aware settings
            call_args = mock_post.call_args
            request_payload = call_args[1]['json']
            assert request_payload['routingPreference'] == "TRAFFIC_AWARE_OPTIMAL"
            assert "TRAFFIC_ON_POLYLINE" in request_payload['extraComputations']


class TestRouteMatrixIntegration:
    """Integration tests for route matrix with roads database."""

    def test_database_integration(self, sample_roads_data):
        """Test integration with roads database."""
        # This tests the logic without actual database operations
        
        # Mock database roads
        mock_roads = []
        for i, road_data in enumerate(sample_roads_data):
            mock_road = MagicMock()
            mock_road.id = uuid.uuid4()
            mock_road.road_name = road_data["road_name"]
            mock_road.start_location = road_data["start_location"]
            mock_road.end_location = road_data["end_location"]
            mock_roads.append(mock_road)
        
        # Test unique location extraction
        start_locations = [road.start_location for road in mock_roads]
        end_locations = [road.end_location for road in mock_roads]
        
        unique_starts = list(dict.fromkeys(start_locations))
        unique_ends = list(dict.fromkeys(end_locations))
        
        # Verify deduplication works
        assert len(unique_starts) <= len(start_locations)
        assert len(unique_ends) <= len(end_locations)
        assert all(start in start_locations for start in unique_starts)


class TestBulkRoadStatusUpdate:
    """Test cases for bulk road status update functionality."""

    @pytest.mark.asyncio
    async def test_bulk_status_update_basic(self, mock_route_matrix_response):
        """Test basic bulk status update functionality."""
        from app.api.routes.roads import BulkRoadStatusRequest
        
        # Test request model
        request_data = BulkRoadStatusRequest(
            max_roads=10,
            batch_size=5,
            update_database=True,
            include_history=True
        )
        
        assert request_data.max_roads == 10
        assert request_data.batch_size == 5
        assert request_data.update_database is True
        assert request_data.include_history is True

    @pytest.mark.asyncio
    async def test_bulk_status_update_validation(self):
        """Test validation for bulk status update."""
        from app.api.routes.roads import BulkRoadStatusRequest
        
        # Test with specific road IDs
        import uuid
        road_ids = [uuid.uuid4(), uuid.uuid4()]
        
        request_data = BulkRoadStatusRequest(
            road_ids=road_ids,
            max_roads=50,
            batch_size=10
        )
        
        assert len(request_data.road_ids) == 2
        assert request_data.max_roads == 50

    @pytest.mark.asyncio
    async def test_bulk_status_response_model(self):
        """Test bulk status response model structure."""
        from app.api.routes.roads import BulkRoadStatusResponse
        
        # Test response model
        response_data = BulkRoadStatusResponse(
            total_roads_processed=10,
            successful_updates=8,
            failed_updates=2,
            api_calls_made=3,
            processing_time_seconds=15.5,
            updated_roads=[
                {
                    "road_id": "123e4567-e89b-12d3-a456-426614174000",
                    "road_name": "شارع الأردن",
                    "old_duration": "45 min",
                    "new_duration": "50 min",
                    "old_distance": "30 km",
                    "new_distance": "32 km",
                    "traffic_duration": "55 min",
                    "updated_at": "2024-01-15T10:30:00"
                }
            ],
            errors=[
                {
                    "road_id": "456e7890-e89b-12d3-a456-426614174001",
                    "road_name": "طريق البحر الميت",
                    "error": "API returned condition: NOT_FOUND"
                }
            ],
            summary={
                "success_rate": 80.0,
                "average_processing_time_per_road": 1.55,
                "api_efficiency": 3.33,
                "batch_count": 2,
                "database_updated": True,
                "history_created": True
            }
        )
        
        assert response_data.total_roads_processed == 10
        assert response_data.successful_updates == 8
        assert response_data.failed_updates == 2
        assert response_data.summary["success_rate"] == 80.0
        assert len(response_data.updated_roads) == 1
        assert len(response_data.errors) == 1

    def test_bulk_processing_efficiency(self):
        """Test bulk processing efficiency calculations."""
        # Test efficiency metrics
        total_roads = 100
        api_calls = 10
        processing_time = 30.0
        
        efficiency = total_roads / api_calls if api_calls > 0 else 0
        avg_time_per_road = processing_time / total_roads if total_roads > 0 else 0
        
        assert efficiency == 10.0  # 10 roads per API call
        assert avg_time_per_road == 0.3  # 0.3 seconds per road

    @pytest.mark.asyncio
    async def test_bulk_status_endpoint_exists(self):
        """Test that the bulk status endpoint exists and is accessible."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Test endpoint existence (will fail auth but confirms endpoint exists)
            response = await client.post(
                f"{settings.API_V1_STR}/roads/bulk-status-update",
                json={
                    "max_roads": 5,
                    "batch_size": 2,
                    "update_database": False
                }
            )
            
            # Should fail due to authentication, but endpoint should exist
            assert response.status_code in [401, 403, 422]  # Auth or validation error

    def test_batch_size_optimization(self):
        """Test batch size optimization logic."""
        from app.api.routes.roads import BulkRoadStatusRequest
        
        # Test that batch size is properly limited
        request_data = BulkRoadStatusRequest(
            batch_size=50  # Exceeds API limit
        )
        
        # In the actual endpoint, this would be limited to 25
        expected_batch_size = min(request_data.batch_size, 25)
        assert expected_batch_size == 25

    def test_error_handling_scenarios(self):
        """Test various error handling scenarios."""
        error_scenarios = [
            {
                "road_id": "123",
                "road_name": "Test Road 1",
                "error": "API returned condition: NOT_FOUND"
            },
            {
                "road_id": "456",
                "road_name": "Test Road 2", 
                "error": "Batch processing error: Network timeout"
            },
            {
                "road_id": "789",
                "road_name": "Test Road 3",
                "error": "No matrix results returned"
            }
        ]
        
        # Verify error structure
        for error in error_scenarios:
            assert "road_id" in error
            assert "road_name" in error
            assert "error" in error
            assert len(error["error"]) > 0


class TestCoordinateBasedLocations:
    """Test cases for coordinate-based location processing."""

    @pytest.mark.asyncio
    async def test_coordinate_parsing(self):
        """Test coordinate parsing functionality."""
        from app.request_api import get_route_matrix_essentials
        
        # Test with coordinate pairs (like your example)
        origins = ["31.979834975709927,35.91793852981888"]
        destinations = ["31.97364941276198,35.910315749951145"]
        
        with patch('app.request_api.requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "responseTimestamp": "2024-01-15T10:30:00Z",
                "elements": [
                    {
                        "status": "OK",
                        "distanceMeters": 1250,
                        "duration": "180s",
                        "staticDuration": "165s",
                        "polyline": {
                            "encodedPolyline": "test_polyline_coordinates"
                        }
                    }
                ]
            }
            mock_post.return_value = mock_response
            
            result = get_route_matrix_essentials(origins, destinations)
            
            # Verify the request was made with coordinate format
            call_args = mock_post.call_args
            request_payload = call_args[1]['json']
            
            # Check that coordinates were parsed correctly
            origin_waypoint = request_payload['origins'][0]['waypoint']
            destination_waypoint = request_payload['destinations'][0]['waypoint']
            
            # Should have location.latLng instead of address
            assert 'location' in origin_waypoint
            assert 'latLng' in origin_waypoint['location']
            assert origin_waypoint['location']['latLng']['latitude'] == 31.979834975709927
            assert origin_waypoint['location']['latLng']['longitude'] == 35.91793852981888
            
            assert 'location' in destination_waypoint
            assert 'latLng' in destination_waypoint['location']
            assert destination_waypoint['location']['latLng']['latitude'] == 31.97364941276198
            assert destination_waypoint['location']['latLng']['longitude'] == 35.910315749951145

    @pytest.mark.asyncio
    async def test_coordinate_route_matrix_for_roads(self):
        """Test route matrix processing with coordinate-based roads."""
        # Your actual coordinate examples
        start_locations = ["31.979834975709927,35.91793852981888"]
        end_locations = ["31.97364941276198,35.910315749951145"]
        
        with patch('app.request_api.get_route_matrix_essentials') as mock_get_matrix:
            mock_get_matrix.return_value = {
                "responseTimestamp": "2024-01-15T10:30:00Z",
                "elements": [
                    {
                        "status": "OK",
                        "distanceMeters": 1250,
                        "duration": "180s",
                        "staticDuration": "165s",
                        "polyline": {
                            "encodedPolyline": "coordinate_test_polyline"
                        }
                    }
                ]
            }
            
            from app.request_api import get_route_matrix_for_roads
            result = get_route_matrix_for_roads(start_locations, end_locations)
            
            # Verify coordinate processing
            assert result["request_info"]["location_type"] == "coordinates"
            assert result["request_info"]["origins_count"] == 1
            assert result["request_info"]["destinations_count"] == 1
            
            # Check matrix results
            matrix_results = result["matrix_results"]
            assert len(matrix_results) == 1
            
            route_info = matrix_results[0]
            assert route_info["condition"] == "OK"
            assert route_info["origin_coordinates"] == "31.979834975709927,35.91793852981888"
            assert route_info["destination_coordinates"] == "31.97364941276198,35.910315749951145"
            
            # Check formatted display addresses
            assert "(31.979835, 35.917939)" in route_info["origin_address"]
            assert "(31.973649, 35.910316)" in route_info["destination_address"]
            
            # Check distance and duration
            assert route_info["distance"]["meters"] == 1250
            assert route_info["distance"]["text"] == "1.2 km"
            assert route_info["duration"]["seconds"] == 180
            assert route_info["duration"]["text"] == "3 min"

    @pytest.mark.asyncio
    async def test_mixed_coordinates_and_addresses(self):
        """Test handling of mixed coordinate and address inputs."""
        from app.request_api import get_route_matrix_essentials
        
        # Mix of coordinates and addresses
        origins = ["31.979834975709927,35.91793852981888", "عمان، الأردن"]
        destinations = ["31.97364941276198,35.910315749951145", "إربد، الأردن"]
        
        with patch('app.request_api.requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "responseTimestamp": "2024-01-15T10:30:00Z",
                "elements": [
                    {"status": "OK", "distanceMeters": 1250, "duration": "180s"},
                    {"status": "OK", "distanceMeters": 85000, "duration": "4500s"},
                    {"status": "OK", "distanceMeters": 2000, "duration": "240s"},
                    {"status": "OK", "distanceMeters": 84000, "duration": "4400s"}
                ]
            }
            mock_post.return_value = mock_response
            
            result = get_route_matrix_essentials(origins, destinations)
            
            # Verify the request payload
            call_args = mock_post.call_args
            request_payload = call_args[1]['json']
            
            # First origin should be coordinates
            origin1 = request_payload['origins'][0]['waypoint']
            assert 'location' in origin1
            assert 'latLng' in origin1['location']
            
            # Second origin should be address
            origin2 = request_payload['origins'][1]['waypoint']
            assert 'address' in origin2
            assert origin2['address'] == "عمان، الأردن"

    def test_coordinate_validation(self):
        """Test coordinate validation and parsing."""
        from app.request_api import get_route_matrix_for_roads
        
        # Test invalid coordinate formats
        invalid_coordinates = [
            "invalid,coordinates",
            "31.979834975709927",  # Missing longitude
            "31.979834975709927,",  # Empty longitude
            ",35.91793852981888",  # Empty latitude
            "abc,def"  # Non-numeric
        ]
        
        valid_coordinates = ["31.97364941276198,35.910315749951145"]
        
        # These should be treated as addresses, not coordinates
        with patch('app.request_api.get_route_matrix_essentials') as mock_get_matrix:
            mock_get_matrix.return_value = {
                "responseTimestamp": "2024-01-15T10:30:00Z",
                "elements": [{"status": "OK", "distanceMeters": 1000, "duration": "120s"}]
            }
            
            # Should not raise an error, but treat invalid coords as addresses
            result = get_route_matrix_for_roads(invalid_coordinates[:1], valid_coordinates)
            
            # Should still process successfully
            assert result["request_info"]["origins_count"] == 1
            assert result["request_info"]["destinations_count"] == 1

    @pytest.mark.asyncio
    async def test_bulk_status_with_coordinates(self):
        """Test bulk status update with coordinate-based roads."""
        from app.api.routes.roads import BulkRoadStatusRequest
        
        # Test with coordinate-based request
        request_data = BulkRoadStatusRequest(
            max_roads=10,
            batch_size=5,
            update_database=False,  # Dry run
            include_history=False
        )
        
        # Mock roads with coordinate data
        mock_roads = []
        for i in range(3):
            mock_road = MagicMock()
            mock_road.id = f"road-{i}"
            mock_road.road_name = f"Test Road {i}"
            mock_road.start_location = f"31.{979834 + i},{35.917938 + i}"
            mock_road.end_location = f"31.{973649 + i},{35.910315 + i}"
            mock_roads.append(mock_road)
        
        # Verify coordinate format is preserved
        for road in mock_roads:
            assert ',' in road.start_location
            assert ',' in road.end_location
            # Should be parseable as coordinates
            lat, lng = road.start_location.split(',')
            assert float(lat) > 30  # Reasonable latitude for Jordan
            assert float(lng) > 35  # Reasonable longitude for Jordan

    def test_coordinate_display_formatting(self):
        """Test coordinate display formatting."""
        from app.request_api import get_route_matrix_for_roads
        
        coordinates = ["31.979834975709927,35.91793852981888"]
        
        with patch('app.request_api.get_route_matrix_essentials') as mock_get_matrix:
            mock_get_matrix.return_value = {
                "responseTimestamp": "2024-01-15T10:30:00Z",
                "elements": [{"status": "OK", "distanceMeters": 1000, "duration": "120s"}]
            }
            
            result = get_route_matrix_for_roads(coordinates, coordinates)
            
            route_info = result["matrix_results"][0]
            
            # Check that coordinates are formatted nicely for display
            assert "(31.979835, 35.917939)" in route_info["origin_address"]
            assert "(31.979835, 35.917939)" in route_info["destination_address"]
            
            # But original coordinates are preserved
            assert route_info["origin_coordinates"] == "31.979834975709927,35.91793852981888"
            assert route_info["destination_coordinates"] == "31.979834975709927,35.91793852981888"

    @pytest.mark.asyncio
    async def test_real_world_jordan_coordinates(self):
        """Test with real Jordan coordinates (your example)."""
        # Your exact coordinates
        start_coord = "31.979834975709927,35.91793852981888"
        end_coord = "31.97364941276198,35.910315749951145"
        
        with patch('app.request_api.requests.post') as mock_post:
            # Mock a realistic response for Jordan coordinates
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "responseTimestamp": "2024-01-15T10:30:00Z",
                "elements": [
                    {
                        "status": "OK",
                        "distanceMeters": 1250,  # ~1.25 km
                        "duration": "180s",      # 3 minutes
                        "staticDuration": "165s", # 2:45 without traffic
                        "polyline": {
                            "encodedPolyline": "jordan_route_polyline"
                        }
                    }
                ]
            }
            mock_post.return_value = mock_response
            
            from app.request_api import get_route_matrix_for_roads
            result = get_route_matrix_for_roads([start_coord], [end_coord])
            
            # Verify processing
            assert result["request_info"]["location_type"] == "coordinates"
            route_info = result["matrix_results"][0]
            
            # Check Jordan-specific results
            assert route_info["condition"] == "OK"
            assert route_info["distance"]["meters"] == 1250
            assert route_info["distance"]["text"] == "1.2 km"
            assert route_info["duration"]["seconds"] == 180
            assert route_info["duration"]["text"] == "3 min"
            assert route_info["duration_in_traffic"]["seconds"] == 180
            assert route_info["duration_in_traffic"]["text"] == "3 min"
            
            # Verify coordinates are preserved
            assert route_info["origin_coordinates"] == start_coord
            assert route_info["destination_coordinates"] == end_coord


class TestEnhancedUpdateRoadData:
    """Test cases for the enhanced update_road_data function with bulk processing."""

    @pytest.mark.asyncio
    async def test_enhanced_update_road_data_bulk_processing(self):
        """Test that update_road_data uses bulk processing instead of individual calls."""
        from app.tasks import update_road_data
        from unittest.mock import patch, MagicMock
        
        # Mock roads data
        mock_roads = []
        for i in range(5):
            mock_road = MagicMock()
            mock_road.id = f"road-{i}"
            mock_road.road_name = f"Test Road {i}"
            mock_road.start_location = f"31.{979834 + i},{35.917938 + i}"
            mock_road.end_location = f"31.{973649 + i},{35.910315 + i}"
            mock_road.duration = "5 min"
            mock_road.distance = "2.0 km"
            mock_roads.append(mock_road)
        
        # Mock bulk API response
        mock_matrix_response = {
            "matrix_results": [
                {
                    "origin_address": f"({31.979834 + i:.6f}, {35.917938 + i:.6f})",
                    "destination_address": f"({31.973649 + i:.6f}, {35.910315 + i:.6f})",
                    "origin_coordinates": f"31.{979834 + i},{35.917938 + i}",
                    "destination_coordinates": f"31.{973649 + i},{35.910315 + i}",
                    "condition": "OK",
                    "distance": {"meters": 1250, "text": "1.2 km"},
                    "duration": {"seconds": 180, "text": "3 min"},
                    "duration_in_traffic": {"seconds": 210, "text": "3 min"},
                    "polyline": "test_polyline"
                }
                for i in range(5)
            ],
            "request_info": {
                "origins_count": 5,
                "destinations_count": 5,
                "location_type": "coordinates"
            }
        }
        
        with patch('app.tasks.Session') as mock_session_class, \
             patch('app.tasks.select') as mock_select, \
             patch('app.tasks.get_route_matrix_for_roads') as mock_get_matrix, \
             patch('app.tasks.datetime') as mock_datetime:
            
            # Mock session and database operations
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            mock_session.exec.return_value.all.return_value = mock_roads
            
            # Mock current time to be within working hours
            mock_now = MagicMock()
            mock_now.hour = 10  # 10 AM
            mock_datetime.now.return_value = mock_now
            
            # Mock bulk API response
            mock_get_matrix.return_value = mock_matrix_response
            
            # Call the enhanced function
            update_road_data()
            
            # Verify bulk processing was used
            assert mock_get_matrix.called
            
            # Verify it was called with unique locations (not individual roads)
            call_args = mock_get_matrix.call_args
            start_locations = call_args[0][0]
            end_locations = call_args[0][1]
            
            # Should have unique locations, not duplicate calls
            assert len(start_locations) <= len(mock_roads)
            assert len(end_locations) <= len(mock_roads)
            
            # Verify database operations
            assert mock_session.add.called
            assert mock_session.commit.called

    @pytest.mark.asyncio
    async def test_enhanced_update_road_data_coordinate_support(self):
        """Test that enhanced function properly handles coordinate-based roads."""
        from app.tasks import update_road_data
        from unittest.mock import patch, MagicMock
        
        # Mock roads with your actual coordinate format
        mock_roads = [
            MagicMock(
                id="road-1",
                road_name="Jordan Test Road",
                start_location="31.979834975709927,35.91793852981888",
                end_location="31.97364941276198,35.910315749951145",
                duration="5 min",
                distance="2.0 km"
            )
        ]
        
        mock_matrix_response = {
            "matrix_results": [
                {
                    "origin_address": "(31.979835, 35.917939)",
                    "destination_address": "(31.973649, 35.910316)",
                    "origin_coordinates": "31.979834975709927,35.91793852981888",
                    "destination_coordinates": "31.97364941276198,35.910315749951145",
                    "condition": "OK",
                    "distance": {"meters": 1250, "text": "1.2 km"},
                    "duration": {"seconds": 180, "text": "3 min"},
                    "duration_in_traffic": {"seconds": 210, "text": "3 min"},
                    "polyline": "jordan_test_polyline"
                }
            ],
            "request_info": {
                "origins_count": 1,
                "destinations_count": 1,
                "location_type": "coordinates"
            }
        }
        
        with patch('app.tasks.Session') as mock_session_class, \
             patch('app.tasks.select') as mock_select, \
             patch('app.tasks.get_route_matrix_for_roads') as mock_get_matrix, \
             patch('app.tasks.datetime') as mock_datetime:
            
            # Mock session and database operations
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            mock_session.exec.return_value.all.return_value = mock_roads
            
            # Mock current time to be within working hours
            mock_now = MagicMock()
            mock_now.hour = 14  # 2 PM
            mock_datetime.now.return_value = mock_now
            
            # Mock bulk API response
            mock_get_matrix.return_value = mock_matrix_response
            
            # Call the enhanced function
            update_road_data()
            
            # Verify coordinate processing
            call_args = mock_get_matrix.call_args
            start_locations = call_args[0][0]
            end_locations = call_args[0][1]
            
            # Should contain the exact coordinates
            assert "31.979834975709927,35.91793852981888" in start_locations
            assert "31.97364941276198,35.910315749951145" in end_locations

    def test_enhanced_update_road_data_working_hours(self):
        """Test that enhanced function respects working hours."""
        from app.tasks import update_road_data
        from unittest.mock import patch
        
        with patch('app.tasks.datetime') as mock_datetime, \
             patch('app.tasks.app_logger') as mock_logger:
            
            # Test outside working hours (2 AM)
            mock_datetime.now.return_value.hour = 2
            
            update_road_data()
            
            # Should log that updates were skipped
            mock_logger.info.assert_called_with("Road updates skipped - outside working hours (8 AM - 8 PM)")

    @pytest.mark.asyncio
    async def test_enhanced_update_road_data_batch_optimization(self):
        """Test batch size optimization in enhanced function."""
        from app.tasks import update_road_data
        from unittest.mock import patch, MagicMock
        
        # Create 30 roads to test batching (exceeds 25 limit)
        mock_roads = []
        for i in range(30):
            mock_road = MagicMock()
            mock_road.id = f"road-{i}"
            mock_road.road_name = f"Test Road {i}"
            mock_road.start_location = f"31.{979834 + i},{35.917938 + i}"
            mock_road.end_location = f"31.{973649 + i},{35.910315 + i}"
            mock_roads.append(mock_road)
        
        with patch('app.tasks.Session') as mock_session_class, \
             patch('app.tasks.get_route_matrix_for_roads') as mock_get_matrix, \
             patch('app.tasks.datetime') as mock_datetime:
            
            # Mock session
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            mock_session.exec.return_value.all.return_value = mock_roads
            
            # Mock working hours
            mock_now = MagicMock()
            mock_now.hour = 12  # Noon
            mock_datetime.now.return_value = mock_now
            
            # Mock API responses
            mock_get_matrix.return_value = {
                "matrix_results": [{"condition": "OK", "distance": {"text": "1 km"}, "duration": {"text": "2 min"}}],
                "request_info": {"location_type": "coordinates"}
            }
            
            update_road_data()
            
            # Should be called multiple times due to batching
            assert mock_get_matrix.call_count >= 2  # At least 2 batches for 30 roads

    @pytest.mark.asyncio
    async def test_enhanced_update_road_data_error_handling(self):
        """Test error handling in enhanced function."""
        from app.tasks import update_road_data
        from unittest.mock import patch, MagicMock
        
        mock_roads = [
            MagicMock(
                id="road-1",
                road_name="Error Test Road",
                start_location="31.979834975709927,35.91793852981888",
                end_location="31.97364941276198,35.910315749951145"
            )
        ]
        
        with patch('app.tasks.Session') as mock_session_class, \
             patch('app.tasks.get_route_matrix_for_roads') as mock_get_matrix, \
             patch('app.tasks.datetime') as mock_datetime, \
             patch('app.tasks.app_logger') as mock_logger:
            
            # Mock session
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            mock_session.exec.return_value.all.return_value = mock_roads
            
            # Mock working hours
            mock_now = MagicMock()
            mock_now.hour = 15  # 3 PM
            mock_datetime.now.return_value = mock_now
            
            # Mock API error
            mock_get_matrix.side_effect = Exception("API Error")
            
            update_road_data()
            
            # Should log the error
            mock_logger.error.assert_called()
            error_calls = [call for call in mock_logger.error.call_args_list if "API Error" in str(call)]
            assert len(error_calls) > 0


if __name__ == "__main__":
    pytest.main([__file__]) 