#!/usr/bin/env python3
"""
Simple scaling test to verify the system works correctly.
"""

import asyncio
import sys
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.new_api_request import TrafficMonitoringAPI


async def test_simple_scaling():
    """Test the scaling system with a small number of roads."""
    
    print("🚀 Testing Traffic Management System Scaling")
    print("=" * 60)
    
    # Test with 5 roads first
    test_roads = [
        {"name": "Test Road 1", "start": "31.9539,35.9106", "end": "31.9600,35.9200"},
        {"name": "Test Road 2", "start": "31.9600,35.9200", "end": "31.9700,35.9300"},
        {"name": "Test Road 3", "start": "31.9700,35.9300", "end": "31.9800,35.9400"},
        {"name": "Test Road 4", "start": "31.9800,35.9400", "end": "31.9900,35.9500"},
        {"name": "Test Road 5", "start": "31.9900,35.9500", "end": "32.0000,35.9600"}
    ]
    
    api = TrafficMonitoringAPI()
    
    try:
        print(f"📊 Testing with {len(test_roads)} roads...")
        result = await api.monitor_roads_at_scale(test_roads)
        
        print(f"\n✅ SUCCESS!")
        print(f"Strategy: {result['scaling_strategy']['name']}")
        print(f"API Calls: {result['api_calls_used']}")
        print(f"Execution Time: {result['execution_time_seconds']}s")
        print(f"Roads Processed: {result['total_roads']}")
        print(f"Jammed Roads: {result['jammed_roads']}")
        
        if 'scaling_metrics' in result:
            print(f"API Efficiency: {result['scaling_metrics']['api_efficiency_percentage']:.1f}%")
            print(f"Roads/Second: {result['scaling_metrics']['roads_per_second']:.1f}")
        
        print(f"\n📊 Traffic Summary:")
        for level, count in result['traffic_summary'].items():
            if count > 0:
                print(f"   {level}: {count} roads")
        
        return True
        
    except Exception as e:
        print(f"\n❌ FAILED: {str(e)}")
        return False


if __name__ == "__main__":
    success = asyncio.run(test_simple_scaling())
    if success:
        print(f"\n🎉 Simple scaling test completed successfully!")
        print(f"🚀 System is ready for larger scale testing!")
    else:
        print(f"\n⚠️ Simple scaling test failed. Please check the configuration.") 