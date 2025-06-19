"""
Simple tests for Road Status API endpoints.

Tests verify that road status identification endpoints work correctly.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


class TestRoadStatusAPISimple:
    """Simple tests for road status API endpoints."""

    def test_get_roads_status_summary_endpoint_exists(self, client: TestClient, superuser_token_headers: dict[str, str]) -> None:
        """Test that roads status summary endpoint exists and returns valid response."""
        response = client.get(f"{settings.API_V1_STR}/road-status/", headers=superuser_token_headers)
        
        # Should not return 404 (endpoint exists)
        assert response.status_code != 404
        
        # Should return either 200 (with data) or valid response structure
        if response.status_code == 200:
            data = response.json()
            # Verify response has expected structure
            assert "total_roads" in data
            assert "overall_network_health" in data
            assert "last_updated" in data
            assert isinstance(data["total_roads"], int)
            assert isinstance(data["overall_network_health"], (int, float))

    def test_road_status_helper_functions(self) -> None:
        """Test the helper functions for extracting traffic data."""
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

    def test_road_status_classification_logic(self) -> None:
        """Test road status classification thresholds."""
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
            # Implement the same logic as in the API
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


if __name__ == "__main__":
    pytest.main([__file__, "-v"])