#!/usr/bin/env python3
"""
Simple test script to verify Google Maps Routes API is working.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.new_api_request import TrafficMonitoringAPI


async def test_google_maps_api():
    """Test the Google Maps Routes API with a simple request."""
    
    # Create API instance
    api = TrafficMonitoringAPI()
    
    print(f"Testing Google Maps Routes API...")
    print(f"API Key: {api.api_key[:10]}..." if api.api_key else "No API key found")
    print(f"Base URL: {api.base_url}")
    
    # Test with multiple roads to verify traffic monitoring
    test_roads = [
        {"name": "Amman-Zarqa Highway", "start": "31.9539,35.9106", "end": "32.0569,35.8469"},
        {"name": "King Abdullah II Street", "start": "31.9500,35.9200", "end": "31.9700,35.9400"},
        {"name": "Mecca Street", "start": "31.9200,35.8900", "end": "31.9800,35.9300"},
        {"name": "Queen Noor Street", "start": "31.9300,35.9100", "end": "31.9600,35.9300"},
        {"name": "Gardens Street", "start": "31.9400,35.9000", "end": "31.9700,35.9200"}
    ]
    
    try:
        print(f"\nTesting traffic monitoring with {len(test_roads)} roads...")
        result = await api.monitor_30_roads_efficiently(test_roads)
        
        print(f"✅ Traffic monitoring successful!")
        print(f"   • Roads monitored: {result['total_roads']}")
        print(f"   • Jammed roads: {result['jammed_roads']}")
        print(f"   • API calls used: {result['api_calls_used']}")
        print(f"   • Processing strategy: {result['processing_strategy']}")
        print(f"   • Execution time: {result['execution_time_seconds']}s")
        
        if result['roads_analysis']:
            print(f"\n   • Road analysis results:")
            for road in result['roads_analysis']:
                status = "🔴 JAMMED" if road['is_jammed'] else "🟢 CLEAR"
                print(f"     - {road['road_name']}: {status}")
                print(f"       Traffic Level: {road['traffic_level']}")
                print(f"       TCI: {road['traffic_congestion_index']}")
                print(f"       Delay: {road['delay_percentage']:.1f}% ({road['delay_minutes']} min)")
                print(f"       Duration: {road['current_duration_minutes']} min (baseline: {road['baseline_duration_minutes']} min)")
                print()
        
        if result['worst_jams']:
            print(f"   • Worst traffic jams:")
            for jam in result['worst_jams']:
                print(f"     - {jam['road_name']}: {jam['delay_percentage']:.1f}% delay ({jam['delay_minutes']} min)")
        
        print(f"\n   • Traffic summary: {result['traffic_summary']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Traffic monitoring failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_google_maps_api())
    sys.exit(0 if success else 1) 