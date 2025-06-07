#!/usr/bin/env python3
"""
Comprehensive verification script to prove that the Traffic Management System
uses only ONE API call for 14 roads using the matrix strategy.

This script will:
1. Monitor actual HTTP requests made to Google Maps API
2. Track the number of API calls
3. Show request/response details
4. Verify the matrix strategy is being used
5. Confirm all 14 roads are processed from a single API response
"""

import sys
import os
import asyncio
import json
from datetime import datetime
from unittest.mock import patch, MagicMock
import httpx

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.new_api_request import TrafficMonitoringAPI
from app.core.config import settings

# Global counter to track API calls
api_call_counter = 0
api_requests_log = []

class APICallTracker:
    """Track all HTTP requests to Google Maps API"""
    
    def __init__(self):
        self.call_count = 0
        self.requests = []
    
    async def track_request(self, original_post, *args, **kwargs):
        """Intercept and track HTTP POST requests"""
        self.call_count += 1
        
        # Extract request details
        url = args[0] if args else kwargs.get('url', 'Unknown')
        headers = kwargs.get('headers', {})
        json_data = kwargs.get('json', {})
        
        request_info = {
            "call_number": self.call_count,
            "timestamp": datetime.now().isoformat(),
            "url": url,
            "method": "POST",
            "headers": {k: v for k, v in headers.items() if k != "X-Goog-Api-Key"},  # Hide API key
            "request_body": json_data,
            "origins_count": len(json_data.get("origins", [])),
            "destinations_count": len(json_data.get("destinations", [])),
            "matrix_elements": len(json_data.get("origins", [])) * len(json_data.get("destinations", []))
        }
        
        self.requests.append(request_info)
        
        print(f"\n🔍 API CALL #{self.call_count} INTERCEPTED:")
        print(f"   📍 URL: {url}")
        print(f"   📊 Origins: {request_info['origins_count']}")
        print(f"   📊 Destinations: {request_info['destinations_count']}")
        print(f"   📊 Matrix Elements: {request_info['matrix_elements']}")
        print(f"   ⏰ Timestamp: {request_info['timestamp']}")
        
        # Call the original method
        response = await original_post(*args, **kwargs)
        
        # Track response
        if hasattr(response, 'json'):
            try:
                response_data = response.json()
                elements_in_response = len(response_data) if isinstance(response_data, list) else len(response_data.get("elements", []))
                print(f"   ✅ Response Status: {response.status_code}")
                print(f"   📊 Elements in Response: {elements_in_response}")
            except:
                print(f"   ✅ Response Status: {response.status_code}")
                print(f"   ⚠️  Could not parse response JSON")
        
        return response

async def verify_single_api_call():
    """Verify that traffic monitoring uses only one API call for 14 roads"""
    
    print("🚦 TRAFFIC MONITORING API CALL VERIFICATION")
    print("=" * 80)
    print("🎯 GOAL: Prove that 14 roads are monitored with ONLY 1 API call")
    print("=" * 80)
    
    # Initialize API call tracker
    tracker = APICallTracker()
    
    # Sample 14 roads (same as in database)
    test_roads = [
        {"name": "King Abdullah II Street", "start": "31.9500,35.9200", "end": "31.9700,35.9400"},
        {"name": "Mecca Street", "start": "31.9200,35.8900", "end": "31.9800,35.9300"},
        {"name": "Queen Noor Street", "start": "31.9300,35.9100", "end": "31.9600,35.9300"},
        {"name": "Gardens Street", "start": "31.9400,35.9000", "end": "31.9700,35.9200"},
        {"name": "Rainbow Street", "start": "31.9450,35.9280", "end": "31.9500,35.9320"},
        {"name": "King Hussein Street", "start": "31.9100,35.9000", "end": "31.9500,35.9200"},
        {"name": "Zahran Street", "start": "31.9400,35.9100", "end": "31.9600,35.9300"},
        {"name": "Queen Rania Street", "start": "31.9200,35.9200", "end": "31.9500,35.9400"},
        {"name": "Prince Hassan Street", "start": "31.9300,35.9000", "end": "31.9600,35.9100"},
        {"name": "Abdoun Bridge", "start": "31.9400,35.9200", "end": "31.9450,35.9250"},
        {"name": "4th Circle - 7th Circle", "start": "31.9300,35.9100", "end": "31.9500,35.9200"},
        {"name": "Sweileh Main Street", "start": "32.0200,35.8700", "end": "32.0400,35.8900"},
        {"name": "Jubeiha Main Road", "start": "32.0100,35.8600", "end": "32.0300,35.8800"},
        {"name": "Khalda Main Street", "start": "31.9800,35.8500", "end": "32.0000,35.8700"}
    ]
    
    print(f"📋 TEST DATA: {len(test_roads)} roads prepared")
    print(f"🔑 API Key configured: {'✅ Yes' if settings.GOOGLE_MAPS_API_KEY else '❌ No'}")
    
    # Analyze locations before API call
    traffic_api = TrafficMonitoringAPI()
    origins = [road["start"] for road in test_roads]
    destinations = [road["end"] for road in test_roads]
    unique_origins = list(set(origins))
    unique_destinations = list(set(destinations))
    
    print(f"\n📊 LOCATION ANALYSIS:")
    print(f"   • Total roads: {len(test_roads)}")
    print(f"   • Total origins: {len(origins)}")
    print(f"   • Unique origins: {len(unique_origins)}")
    print(f"   • Total destinations: {len(destinations)}")
    print(f"   • Unique destinations: {len(unique_destinations)}")
    print(f"   • Matrix elements needed: {len(unique_origins)} × {len(unique_destinations)} = {len(unique_origins) * len(unique_destinations)}")
    
    # Determine expected strategy
    matrix_elements = len(unique_origins) * len(unique_destinations)
    expected_strategy = "matrix" if (matrix_elements <= 625 and len(unique_origins) <= 25 and len(unique_destinations) <= 25) else "individual"
    expected_api_calls = 1 if expected_strategy == "matrix" else len(test_roads)
    
    print(f"\n🎯 EXPECTED BEHAVIOR:")
    print(f"   • Strategy: {expected_strategy}")
    print(f"   • Expected API calls: {expected_api_calls}")
    print(f"   • Matrix limit check: {matrix_elements} ≤ 625 = {matrix_elements <= 625}")
    print(f"   • Origins limit check: {len(unique_origins)} ≤ 25 = {len(unique_origins) <= 25}")
    print(f"   • Destinations limit check: {len(unique_destinations)} ≤ 25 = {len(unique_destinations) <= 25}")
    
    # Patch httpx.AsyncClient.post to track API calls
    with patch.object(httpx.AsyncClient, 'post', side_effect=tracker.track_request) as mock_post:
        print(f"\n🔍 STARTING TRAFFIC MONITORING WITH API CALL TRACKING...")
        print("-" * 60)
        
        try:
            # Execute traffic monitoring
            result = await traffic_api.monitor_30_roads_efficiently(test_roads)
            
            print("-" * 60)
            print(f"✅ TRAFFIC MONITORING COMPLETED")
            
            # Analyze results
            print(f"\n📊 MONITORING RESULTS:")
            print(f"   • Roads processed: {result['total_roads']}")
            print(f"   • Jammed roads: {result['jammed_roads']}")
            print(f"   • Reported API calls: {result['api_calls_used']}")
            print(f"   • Processing strategy: {result['processing_strategy']}")
            print(f"   • Execution time: {result['execution_time_seconds']}s")
            
            # Verify API call tracking
            print(f"\n🔍 API CALL VERIFICATION:")
            print(f"   • Actual HTTP requests made: {tracker.call_count}")
            print(f"   • Reported API calls used: {result['api_calls_used']}")
            print(f"   • Match: {'✅ YES' if tracker.call_count == result['api_calls_used'] else '❌ NO'}")
            
            # Detailed request analysis
            if tracker.requests:
                print(f"\n📋 DETAILED REQUEST ANALYSIS:")
                for i, req in enumerate(tracker.requests, 1):
                    print(f"   Request #{i}:")
                    print(f"     • URL: {req['url']}")
                    print(f"     • Origins: {req['origins_count']}")
                    print(f"     • Destinations: {req['destinations_count']}")
                    print(f"     • Matrix elements: {req['matrix_elements']}")
                    print(f"     • Timestamp: {req['timestamp']}")
            
            # Efficiency analysis
            roads_per_api_call = result['total_roads'] / result['api_calls_used'] if result['api_calls_used'] > 0 else 0
            print(f"\n⚡ EFFICIENCY ANALYSIS:")
            print(f"   • Roads per API call: {roads_per_api_call:.1f}")
            print(f"   • API efficiency: {'🚀 EXCELLENT' if roads_per_api_call >= 10 else '⚠️ COULD BE BETTER'}")
            
            # Final verification
            print(f"\n🎯 FINAL VERIFICATION:")
            single_call_success = (tracker.call_count == 1 and result['api_calls_used'] == 1 and result['processing_strategy'] == 'matrix')
            print(f"   • Single API call used: {'✅ CONFIRMED' if single_call_success else '❌ FAILED'}")
            print(f"   • All roads processed: {'✅ YES' if result['total_roads'] == len(test_roads) else '❌ NO'}")
            print(f"   • Matrix strategy used: {'✅ YES' if result['processing_strategy'] == 'matrix' else '❌ NO'}")
            
            if single_call_success:
                print(f"\n🎉 SUCCESS: Traffic monitoring uses EXACTLY 1 API call for {len(test_roads)} roads!")
                print(f"🎯 EFFICIENCY: {roads_per_api_call:.1f} roads per API call")
                print(f"💰 COST EFFECTIVE: Optimal API usage achieved")
            else:
                print(f"\n⚠️ WARNING: Expected 1 API call but got {tracker.call_count}")
                print(f"🔍 INVESTIGATION NEEDED: Check strategy selection logic")
            
            return {
                "success": single_call_success,
                "actual_api_calls": tracker.call_count,
                "reported_api_calls": result['api_calls_used'],
                "roads_processed": result['total_roads'],
                "strategy_used": result['processing_strategy'],
                "efficiency": roads_per_api_call,
                "requests_log": tracker.requests
            }
            
        except Exception as e:
            print(f"\n❌ ERROR during traffic monitoring: {str(e)}")
            print(f"🔍 API calls made before error: {tracker.call_count}")
            return {
                "success": False,
                "error": str(e),
                "api_calls_made": tracker.call_count,
                "requests_log": tracker.requests
            }

async def main():
    """Main verification function"""
    print("🚀 Starting comprehensive API call verification...")
    
    # Check API key
    if not settings.GOOGLE_MAPS_API_KEY:
        print("❌ ERROR: GOOGLE_MAPS_API_KEY not configured")
        print("💡 Please set the API key in your environment variables")
        return
    
    # Run verification
    result = await verify_single_api_call()
    
    # Save detailed log
    log_file = f"api_verification_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(log_file, 'w') as f:
        json.dump(result, f, indent=2, default=str)
    
    print(f"\n📄 Detailed log saved to: {log_file}")
    print("🏁 Verification completed!")

if __name__ == "__main__":
    asyncio.run(main()) 