"""
Performance and load testing for traffic monitoring system.
Tests API efficiency, batching logic, memory usage, and concurrent operations.
"""

import pytest
import asyncio
import time
import psutil
import os
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime, timezone, timedelta
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.new_api_request import TrafficMonitoringAPI, traffic_monitor
from app.tasks import update_road_data, monitor_amman_traffic


class TestAPIEfficiencyAndBatching:
    """Test API efficiency and batching logic performance."""

    @pytest.fixture
    def api_client(self):
        return TrafficMonitoringAPI()

    def test_api_call_efficiency_calculation(self, api_client):
        """Test API call efficiency calculations."""
        # Test matrix strategy efficiency
        origins = [f"31.{950 + i},{35.920}" for i in range(5)]
        destinations = [f"31.{970 + i},{35.940}" for i in range(5)]
        
        origins_unique, destinations_unique, strategy = api_client._analyze_locations([
            {"name": f"Road {i}", "start": origins[i], "end": destinations[i]}
            for i in range(5)
        ])
        
        assert strategy == "matrix"
        
        # Calculate efficiency metrics
        efficiency = api_client._calculate_efficiency_metrics(
            origins_unique, destinations_unique, 1, strategy
        )
        
        assert efficiency["matrix_elements_used"] == 25  # 5x5 matrix
        assert efficiency["api_calls_per_road"] == 0.2   # 1 call / 5 roads
        assert efficiency["strategy_chosen"] == "matrix"

    def test_batching_optimization_large_dataset(self, api_client):
        """Test batching optimization with large road datasets."""
        # Create 100 roads to test batching
        roads_list = [
            {"name": f"Road {i}", "start": f"31.{950 + i % 20},{35.920}", "end": f"31.{970 + i % 20},{35.940}"}
            for i in range(100)
        ]
        
        origins, destinations, strategy = api_client._analyze_locations(roads_list)
        
        # Should fallback to individual strategy for large datasets
        if len(set(origins)) > 25 or len(set(destinations)) > 25:
            assert strategy == "individual"
        else:
            assert strategy == "matrix"

    @pytest.mark.asyncio
    async def test_matrix_vs_individual_performance(self, api_client):
        """Compare performance between matrix and individual strategies."""
        roads_list = [
            {"name": f"Road {i}", "start": f"31.{950 + i},35.{920 + i}", "end": f"31.{970 + i},35.{940 + i}"}
            for i in range(10)
        ]
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "elements": [{"status": {"code": "OK"}, "duration": "300s", "staticDuration": "290s"}] * 10
            }
            mock_client.post.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            # Test matrix approach
            start_time = time.time()
            origins = list(set([road["start"] for road in roads_list]))
            destinations = list(set([road["end"] for road in roads_list]))
            await api_client._monitor_with_matrix_approach(origins, destinations)
            matrix_time = time.time() - start_time
            
            # Reset mock
            mock_client.reset_mock()
            
            # Test individual approach
            start_time = time.time()
            await api_client._monitor_with_individual_approach(roads_list)
            individual_time = time.time() - start_time
            
            # Matrix should be faster (fewer API calls)
            print(f"Matrix time: {matrix_time:.3f}s, Individual time: {individual_time:.3f}s")
            # Note: In mocked environment, timing might not reflect real performance

    def test_memory_usage_with_large_datasets(self, api_client):
        """Test memory usage patterns with large road datasets."""
        import tracemalloc
        
        # Start memory tracing
        tracemalloc.start()
        
        # Create large dataset
        large_roads_list = [
            {"name": f"Road {i}", "start": f"31.{950 + i % 50},{35.920}", "end": f"31.{970 + i % 50},{35.940}"}
            for i in range(1000)
        ]
        
        # Measure memory before processing
        snapshot1 = tracemalloc.take_snapshot()
        
        # Process roads (analyze locations)
        origins, destinations, strategy = api_client._analyze_locations(large_roads_list)
        
        # Measure memory after processing
        snapshot2 = tracemalloc.take_snapshot()
        
        # Calculate memory difference
        top_stats = snapshot2.compare_to(snapshot1, 'lineno')
        total_memory_mb = sum(stat.size_diff for stat in top_stats) / 1024 / 1024
        
        print(f"Memory usage for 1000 roads: {total_memory_mb:.2f} MB")
        
        # Memory usage should be reasonable (less than 100MB for this operation)
        assert total_memory_mb < 100
        
        tracemalloc.stop()

    @pytest.mark.asyncio
    async def test_concurrent_api_calls_performance(self, api_client):
        """Test performance of concurrent API calls."""
        import aiohttp
        
        # Create multiple road requests
        road_requests = [
            (["31.9500,35.9200"], ["31.9700,35.9400"]),
            (["31.9600,35.9300"], ["31.9800,35.9500"]),
            (["31.9400,35.9100"], ["31.9600,35.9300"]),
        ]
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "elements": [{"status": {"code": "OK"}, "duration": "300s", "staticDuration": "290s"}]
            }
            mock_client.post.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            # Test concurrent execution
            start_time = time.time()
            tasks = [
                api_client.get_route_matrix_for_traffic_jams(origins, destinations)
                for origins, destinations in road_requests
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            concurrent_time = time.time() - start_time
            
            # Reset mock for sequential test
            mock_client.reset_mock()
            
            # Test sequential execution
            start_time = time.time()
            for origins, destinations in road_requests:
                await api_client.get_route_matrix_for_traffic_jams(origins, destinations)
            sequential_time = time.time() - start_time
            
            print(f"Concurrent: {concurrent_time:.3f}s, Sequential: {sequential_time:.3f}s")
            
            # Verify all requests completed successfully
            assert len(results) == 3
            for result in results:
                assert not isinstance(result, Exception)


class TestRealTimeDataProcessing:
    """Test real-time data processing performance."""

    @pytest.mark.asyncio
    async def test_traffic_monitoring_30_roads_performance(self):
        """Test monitoring 30 roads within performance targets."""
        from app.new_api_request import SAMPLE_AMMAN_ROADS
        
        roads_list = SAMPLE_AMMAN_ROADS[:30]  # Use exactly 30 roads
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "responseTimestamp": datetime.now(timezone.utc).isoformat(),
                "elements": [
                    {"status": {"code": "OK"}, "duration": "360s", "staticDuration": "300s"}
                ] * 30
            }
            mock_client.post.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            start_time = time.time()
            result = await traffic_monitor.monitor_30_roads_efficiently(roads_list)
            execution_time = time.time() - start_time
            
            # Performance targets
            assert execution_time < 30.0  # Should complete within 30 seconds
            assert result["api_calls_used"] <= 10  # Should use minimal API calls
            assert result["total_roads"] == 30
            
            print(f"30 roads monitored in {execution_time:.2f}s using {result['api_calls_used']} API calls")

    def test_bulk_road_update_performance(self):
        """Test bulk road update performance."""
        from app.tasks import update_road_data
        from freezegun import freeze_time
        
        # Matrix API functionality has been removed - skipping this test
        pytest.skip("Matrix API functionality has been removed from the project")
        with freeze_time("2024-01-15 14:30:00"):  # Working hours
            with patch('app.tasks.Session') as mock_session_class:
                 # patch('app.tasks.get_route_matrix_for_roads') as mock_api:  # Matrix API removed
                
                # Mock 50 roads
                mock_session = MagicMock()
                mock_session_class.return_value = mock_session
                
                mock_roads = [
                    MagicMock(
                        id=uuid.uuid4(),
                        road_name=f"Road {i}",
                        start_location=f"31.{950 + i % 20},{35.920}",
                        end_location=f"31.{970 + i % 20},{35.940}",
                        duration="5 min",
                        distance="2.0 km"
                    )
                    for i in range(50)
                ]
                mock_session.exec.return_value.all.return_value = mock_roads
                
                # Mock API response
                mock_api.return_value = {
                    "matrix_results": [
                        {"condition": "ROUTE_EXISTS", "distance": {"text": "2.0 km"}, "duration": {"text": "5 min"}}
                    ] * 25,  # Batch size
                    "request_info": {"location_type": "coordinates"}
                }
                
                start_time = time.time()
                update_road_data()
                execution_time = time.time() - start_time
                
                # Should complete within reasonable time
                assert execution_time < 10.0  # 10 seconds for 50 roads
                
                # Should use batching to minimize API calls
                assert mock_api.call_count >= 2  # At least 2 batches for 50 roads

    @pytest.mark.asyncio
    async def test_continuous_monitoring_simulation(self):
        """Simulate continuous monitoring performance over time."""
        monitoring_intervals = 5  # Simulate 5 monitoring cycles
        
        execution_times = []
        api_call_counts = []
        
        for cycle in range(monitoring_intervals):
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_response = AsyncMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "elements": [{"status": {"code": "OK"}, "duration": "300s", "staticDuration": "290s"}] * 10
                }
                mock_client.post.return_value = mock_response
                mock_client_class.return_value.__aenter__.return_value = mock_client
                
                # Simulate smaller road set for frequent monitoring
                roads_list = [
                    {"name": f"Road {i}", "start": f"31.{950 + i},{35.920}", "end": f"31.{970 + i},{35.940}"}
                    for i in range(10)
                ]
                
                start_time = time.time()
                result = await traffic_monitor.monitor_30_roads_efficiently(roads_list)
                execution_time = time.time() - start_time
                
                execution_times.append(execution_time)
                api_call_counts.append(result["api_calls_used"])
        
        # Analyze performance consistency
        avg_execution_time = sum(execution_times) / len(execution_times)
        max_execution_time = max(execution_times)
        total_api_calls = sum(api_call_counts)
        
        print(f"Continuous monitoring - Avg: {avg_execution_time:.2f}s, Max: {max_execution_time:.2f}s")
        print(f"Total API calls: {total_api_calls}")
        
        # Performance consistency checks
        assert avg_execution_time < 5.0  # Average should be under 5 seconds
        assert max_execution_time < 10.0  # No single cycle should exceed 10 seconds
        assert total_api_calls <= monitoring_intervals * 5  # Reasonable API usage


class TestDatabasePerformance:
    """Test database performance and optimization."""

    def test_bulk_insert_performance(self, db_session):
        """Test bulk insert performance for traffic monitoring data."""
        from app.models.models import Roads, TrafficMonitoring, TrafficLevel
        
        # Create test roads
        roads = []
        for i in range(100):
            road = Roads(
                road_name=f"Performance Test Road {i}",
                start_location=f"31.{950 + i},{35.920}",
                end_location=f"31.{970 + i},{35.940}",
                distance=f"{2 + i % 10}.0 km",
                duration=f"{5 + i % 10} min"
            )
            roads.append(road)
        
        # Measure bulk insert time
        start_time = time.time()
        db_session.add_all(roads)
        db_session.commit()
        roads_insert_time = time.time() - start_time
        
        print(f"Bulk inserted 100 roads in {roads_insert_time:.3f}s")
        
        # Create monitoring session
        from app.models.models import TrafficMonitoringSession, TrafficMonitoringStatus
        session = TrafficMonitoringSession(
            total_roads_monitored=100,
            jammed_roads_count=30,
            api_calls_used=5,
            processing_strategy="matrix",
            status=TrafficMonitoringStatus.active,
            execution_time_seconds=10.0,
            session_start=datetime.now(timezone.utc),
            session_end=datetime.now(timezone.utc)
        )
        db_session.add(session)
        db_session.commit()
        db_session.refresh(session)
        
        # Create traffic monitoring records
        traffic_records = []
        for road in roads:
            traffic = TrafficMonitoring(
                road_id=road.id,
                monitoring_session_id=session.id,
                traffic_level=TrafficLevel.moderate,
                traffic_congestion_index=0.4,
                delay_percentage=40.0,
                current_duration_minutes=6,
                baseline_duration_minutes=4,
                delay_minutes=2,
                is_jammed=True,
                departure_time=datetime.now(timezone.utc),
                api_response_data={"test": True},
                processing_strategy="matrix",
                api_calls_used=1
            )
            traffic_records.append(traffic)
        
        # Measure bulk insert time for traffic records
        start_time = time.time()
        db_session.add_all(traffic_records)
        db_session.commit()
        traffic_insert_time = time.time() - start_time
        
        print(f"Bulk inserted 100 traffic records in {traffic_insert_time:.3f}s")
        
        # Performance targets
        assert roads_insert_time < 2.0  # Roads should insert quickly
        assert traffic_insert_time < 5.0  # Traffic records (with JSON) should insert reasonably fast

    def test_query_performance_with_indexes(self, db_session):
        """Test query performance with indexed columns."""
        from app.models.models import TrafficMonitoring, TrafficLevel
        from sqlmodel import select
        
        # This test assumes data exists from previous test or fixtures
        # Test indexed queries
        
        # Query by is_jammed (indexed)
        start_time = time.time()
        jammed_roads = db_session.exec(
            select(TrafficMonitoring).where(TrafficMonitoring.is_jammed == True)
        ).all()
        jammed_query_time = time.time() - start_time
        
        # Query by traffic_level (indexed)
        start_time = time.time()
        moderate_traffic = db_session.exec(
            select(TrafficMonitoring).where(TrafficMonitoring.traffic_level == TrafficLevel.moderate)
        ).all()
        level_query_time = time.time() - start_time
        
        # Query by created_at (indexed for time series)
        start_time = time.time()
        recent_records = db_session.exec(
            select(TrafficMonitoring).where(
                TrafficMonitoring.created_at >= datetime.now() - timedelta(hours=1)
            )
        ).all()
        time_query_time = time.time() - start_time
        
        print(f"Query times - Jammed: {jammed_query_time:.3f}s, Level: {level_query_time:.3f}s, Time: {time_query_time:.3f}s")
        
        # Queries should be fast with proper indexing
        assert jammed_query_time < 1.0
        assert level_query_time < 1.0
        assert time_query_time < 1.0


class TestConcurrencyAndThreadSafety:
    """Test concurrency and thread safety."""

    @pytest.mark.asyncio
    async def test_concurrent_traffic_monitoring_sessions(self):
        """Test multiple concurrent traffic monitoring sessions."""
        async def monitor_session(session_id):
            roads_list = [
                {"name": f"Road {session_id}-{i}", "start": f"31.{950 + i},{35.920}", "end": f"31.{970 + i},{35.940}"}
                for i in range(5)
            ]
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_response = AsyncMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "elements": [{"status": {"code": "OK"}, "duration": "300s", "staticDuration": "290s"}] * 5
                }
                mock_client.post.return_value = mock_response
                mock_client_class.return_value.__aenter__.return_value = mock_client
                
                return await traffic_monitor.monitor_30_roads_efficiently(roads_list)
        
        # Run 3 concurrent monitoring sessions
        tasks = [monitor_session(i) for i in range(3)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All sessions should complete successfully
        assert len(results) == 3
        for result in results:
            assert not isinstance(result, Exception)
            assert result["total_roads"] == 5

    def test_thread_safety_with_concurrent_requests(self):
        """Test thread safety with concurrent requests."""
        def worker_function(worker_id):
            """Worker function for thread pool testing."""
            from app.new_api_request import TrafficMonitoringAPI
            
            api_client = TrafficMonitoringAPI()
            
            # Simulate coordinate parsing (thread-safe operation)
            coordinates = [f"31.{950 + i},35.{920 + i}" for i in range(10)]
            parsed_results = []
            
            for coord in coordinates:
                try:
                    parsed = api_client._parse_coordinates(coord)
                    parsed_results.append(parsed)
                except Exception as e:
                    parsed_results.append(f"Error: {str(e)}")
            
            return {
                "worker_id": worker_id,
                "processed_count": len(parsed_results),
                "success_count": len([r for r in parsed_results if isinstance(r, dict)])
            }
        
        # Use ThreadPoolExecutor to simulate concurrent access
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(worker_function, i) for i in range(5)]
            results = [future.result() for future in as_completed(futures)]
        
        # All workers should complete successfully
        assert len(results) == 5
        for result in results:
            assert result["processed_count"] == 10
            assert result["success_count"] == 10

    @pytest.mark.asyncio
    async def test_rate_limiting_with_concurrent_calls(self):
        """Test rate limiting behavior with concurrent API calls."""
        from app.new_api_request import TrafficMonitoringAPI
        
        api_client = TrafficMonitoringAPI()
        
        async def make_api_call(call_id):
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                
                # Simulate rate limiting for some calls
                if call_id % 3 == 0:  # Every 3rd call gets rate limited
                    mock_response = AsyncMock()
                    mock_response.status_code = 429
                    mock_response.text = "Rate limit exceeded"
                    mock_client.post.return_value = mock_response
                else:
                    mock_response = AsyncMock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "elements": [{"status": {"code": "OK"}, "duration": "300s"}]
                    }
                    mock_client.post.return_value = mock_response
                
                mock_client_class.return_value.__aenter__.return_value = mock_client
                
                try:
                    result = await api_client.get_route_matrix_for_traffic_jams(
                        [f"31.{950 + call_id},{35.920}"], [f"31.{970 + call_id},{35.940}"]
                    )
                    return {"call_id": call_id, "status": "success", "result": result}
                except Exception as e:
                    return {"call_id": call_id, "status": "error", "error": str(e)}
        
        # Make 9 concurrent calls (3 should fail with rate limiting)
        tasks = [make_api_call(i) for i in range(9)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        success_count = len([r for r in results if r.get("status") == "success"])
        error_count = len([r for r in results if r.get("status") == "error"])
        
        print(f"Concurrent calls - Success: {success_count}, Errors: {error_count}")
        
        # Should handle rate limiting gracefully
        assert success_count == 6  # 6 successful calls
        assert error_count == 3   # 3 rate-limited calls


class TestSystemResourceUsage:
    """Test system resource usage patterns."""

    def test_cpu_usage_during_processing(self):
        """Monitor CPU usage during traffic processing."""
        import psutil
        
        # Get initial CPU usage
        initial_cpu = psutil.cpu_percent(interval=1)
        
        # Simulate heavy processing
        from app.new_api_request import TrafficMonitoringAPI
        api_client = TrafficMonitoringAPI()
        
        # Process many roads
        large_roads_list = [
            {"name": f"Road {i}", "start": f"31.{950 + i % 100},{35.920}", "end": f"31.{970 + i % 100},{35.940}"}
            for i in range(500)
        ]
        
        # Monitor CPU during processing
        start_time = time.time()
        origins, destinations, strategy = api_client._analyze_locations(large_roads_list)
        processing_time = time.time() - start_time
        
        final_cpu = psutil.cpu_percent(interval=1)
        
        print(f"CPU usage - Initial: {initial_cpu}%, Final: {final_cpu}%")
        print(f"Processing time for 500 roads: {processing_time:.3f}s")
        
        # CPU usage should remain reasonable
        assert processing_time < 5.0  # Should process quickly
        
    def test_memory_usage_monitoring(self):
        """Monitor memory usage during large dataset processing."""
        import psutil
        import gc
        
        # Get initial memory usage
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process large dataset
        from app.new_api_request import TrafficMonitoringAPI
        api_client = TrafficMonitoringAPI()
        
        # Create large dataset in memory
        large_dataset = []
        for i in range(1000):
            large_dataset.append({
                "name": f"Road {i}",
                "start": f"31.{950 + i % 100},{35.920}",
                "end": f"31.{970 + i % 100},{35.940}",
                "metadata": {"index": i, "data": "x" * 100}  # Add some bulk
            })
        
        # Process dataset
        origins, destinations, strategy = api_client._analyze_locations(large_dataset)
        
        # Get peak memory usage
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Clean up
        del large_dataset
        del origins
        del destinations
        gc.collect()
        
        # Get final memory usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        print(f"Memory usage - Initial: {initial_memory:.1f}MB, Peak: {peak_memory:.1f}MB, Final: {final_memory:.1f}MB")
        
        # Memory should be cleaned up properly
        memory_increase = peak_memory - initial_memory
        memory_cleanup = peak_memory - final_memory
        
        assert memory_increase < 500  # Should not use excessive memory
        assert memory_cleanup > memory_increase * 0.5  # Should clean up at least 50% of used memory


class TestAPIUsageOptimization:
    """Test API usage optimization patterns."""

    def test_monthly_api_usage_tracking(self):
        """Test monthly API usage tracking and optimization."""
        from app.tasks import get_traffic_monitoring_statistics
        
        with patch('app.tasks.Session') as mock_session_class:
            mock_session = MagicMock()
            mock_session_class.return_value = mock_session
            
            # Mock traffic monitoring sessions
            mock_sessions = [
                MagicMock(
                    api_calls_used=5,
                    total_roads_monitored=30,
                    jammed_roads_count=8,
                    session_start=datetime(2024, 1, 15, 10, 30)
                )
                for _ in range(100)  # 100 monitoring sessions
            ]
            
            mock_session.exec.return_value.all.side_effect = [mock_sessions, []]
            
            result = get_traffic_monitoring_statistics()
            
            # Verify API usage calculations
            total_api_calls = result["api_usage"]["total_calls_this_month"]
            usage_percentage = result["api_usage"]["usage_percentage"]
            remaining_calls = result["api_usage"]["remaining_calls"]
            
            assert total_api_calls == 500  # 100 sessions * 5 calls each
            assert usage_percentage == 10.0  # 500/5000 * 100
            assert remaining_calls == 4500  # 5000 - 500
            
            print(f"API Usage - Total: {total_api_calls}, Percentage: {usage_percentage}%, Remaining: {remaining_calls}")

    def test_api_efficiency_optimization(self):
        """Test API efficiency optimization strategies."""
        from app.new_api_request import TrafficMonitoringAPI
        
        api_client = TrafficMonitoringAPI()
        
        # Test different road configurations for optimization
        test_scenarios = [
            {
                "name": "Small dense area (matrix optimal)",
                "roads": [
                    {"name": f"Road {i}", "start": "31.9500,35.9200", "end": f"31.{9510 + i},{35.{9210 + i}}"}
                    for i in range(5)
                ],
                "expected_strategy": "matrix"
            },
            {
                "name": "Large sparse area (individual optimal)",
                "roads": [
                    {"name": f"Road {i}", "start": f"31.{950 + i * 5},{35.920}", "end": f"31.{970 + i * 5},{35.940}"}
                    for i in range(30)
                ],
                "expected_strategy": "individual"
            }
        ]
        
        for scenario in test_scenarios:
            origins, destinations, strategy = api_client._analyze_locations(scenario["roads"])
            
            efficiency_metrics = api_client._calculate_efficiency_metrics(
                origins, destinations, 1 if strategy == "matrix" else len(scenario["roads"]), strategy
            )
            
            print(f"Scenario: {scenario['name']}")
            print(f"  Strategy: {strategy} (expected: {scenario['expected_strategy']})")
            print(f"  API efficiency: {efficiency_metrics['api_efficiency_percentage']:.1f}%")
            print(f"  API calls per road: {efficiency_metrics['api_calls_per_road']:.2f}")
            
            # Verify strategy selection
            if len(origins) <= 25 and len(destinations) <= 25:
                matrix_elements = len(origins) * len(destinations)
                if matrix_elements <= 625:
                    assert strategy == "matrix"
            else:
                assert strategy == "individual"