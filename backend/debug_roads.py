#!/usr/bin/env python3
"""
Debug script for testing road data and Google Routes API calls.
This script helps identify issues with road locations and API requests.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlmodel import Session, select
from app.core.db import engine
from app.models.models import Roads
# Matrix API functionality removed - import commented out
# from app.request_api import get_route_matrix_for_roads
from app.core.logger import app_logger
import json


def debug_road_data():
    """Debug road data and test API calls."""
    print("🔍 Starting road data debug...")
    
    # Create database session
    session = Session(engine)
    
    try:
        # Get all roads from database
        roads = session.exec(select(Roads)).all()
        
        if not roads:
            print("❌ No roads found in database")
            return
        
        print(f"📊 Found {len(roads)} roads in database")
        
        # Analyze road data
        print("\n🔍 Analyzing road data:")
        for i, road in enumerate(roads[:10]):  # Check first 10 roads
            print(f"\nRoad {i+1}: {road.road_name}")
            print(f"  • ID: {road.id}")
            print(f"  • Start: '{road.start_location}'")
            print(f"  • End: '{road.end_location}'")
            print(f"  • Start length: {len(road.start_location) if road.start_location else 0}")
            print(f"  • End length: {len(road.end_location) if road.end_location else 0}")
            print(f"  • Start type: {type(road.start_location)}")
            print(f"  • End type: {type(road.end_location)}")
            
            # Check for empty or None values
            if not road.start_location:
                print(f"  ⚠️ WARNING: Start location is empty/None")
            if not road.end_location:
                print(f"  ⚠️ WARNING: End location is empty/None")
            
            # Check for coordinate format
            if road.start_location and ',' in road.start_location:
                print(f"  ✅ Start appears to be coordinates")
            else:
                print(f"  📍 Start appears to be address")
                
            if road.end_location and ',' in road.end_location:
                print(f"  ✅ End appears to be coordinates")
            else:
                print(f"  📍 End appears to be address")
        
        # Test with first valid road
        valid_roads = [road for road in roads if road.start_location and road.end_location]
        
        if not valid_roads:
            print("❌ No valid roads found (all have empty locations)")
            return
        
        test_road = valid_roads[0]
        print(f"\n🧪 Testing API call with road: {test_road.road_name}")
        print(f"  • Start: {test_road.start_location}")
        print(f"  • End: {test_road.end_location}")
        
        # Matrix API functionality removed - API call commented out
        print("⚠️ Matrix API functionality has been removed - skipping API test")
        # try:
        #     # Test single road API call
        #     result = get_route_matrix_for_roads(
        #         [test_road.start_location], 
        #         [test_road.end_location]
        #     )
        #     
        #     print("✅ API call successful!")
        #     print(f"📊 Result summary:")
        #     print(f"  • Matrix results: {len(result.get('matrix_results', []))}")
        #     print(f"  • Request info: {result.get('request_info', {})}")
        #     
        #     if result.get('matrix_results'):
        #         route_info = result['matrix_results'][0]
        #         print(f"  • Condition: {route_info.get('condition')}")
        #         print(f"  • Distance: {route_info.get('distance')}")
        #         print(f"  • Duration: {route_info.get('duration')}")
        #     
        # except Exception as e:
        #     print(f"❌ API call failed: {str(e)}")
        #     print(f"   Error type: {type(e)}")
            
        # Test batch processing with first few roads
        print(f"\n🧪 Testing batch processing with first 4 roads...")
        batch_roads = valid_roads[:4]
        
        start_locations = [road.start_location for road in batch_roads]
        end_locations = [road.end_location for road in batch_roads]
        
        print(f"Batch details:")
        print(f"  • Roads count: {len(batch_roads)}")
        print(f"  • Start locations: {start_locations}")
        print(f"  • End locations: {end_locations}")
        print(f"  • Unique starts: {len(set(start_locations))}")
        print(f"  • Unique ends: {len(set(end_locations))}")
        
        try:
            # Remove duplicates like the actual function does
            unique_starts = list(dict.fromkeys(start_locations))
            unique_ends = list(dict.fromkeys(end_locations))
            
            print(f"After deduplication:")
            print(f"  • Unique starts: {unique_starts}")
            print(f"  • Unique ends: {unique_ends}")
            
            # Matrix API functionality removed - batch API call commented out
            print("⚠️ Matrix API functionality has been removed - skipping batch API test")
            # result = get_route_matrix_for_roads(unique_starts, unique_ends)
            # 
            # print("✅ Batch API call successful!")
            # print(f"📊 Batch result summary:")
            # print(f"  • Matrix results: {len(result.get('matrix_results', []))}")
            # print(f"  • Request info: {result.get('request_info', {})}")
            
        except Exception as e:
            print(f"❌ Script error: {str(e)}")
            print(f"   Error type: {type(e)}")
            
            # Try to get more details about the error
            if hasattr(e, 'detail'):
                print(f"   Error detail: {e.detail}")
    
    except Exception as e:
        print(f"❌ Debug script failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        session.close()


def check_api_key():
    """Check if Google Maps API key is configured."""
    from app.core.config import settings
    
    print("🔑 Checking API key configuration...")
    
    if hasattr(settings, 'GOOGLE_MAPS_API_KEY'):
        api_key = settings.GOOGLE_MAPS_API_KEY
        if api_key:
            print(f"✅ API key is configured (length: {len(api_key)})")
            print(f"   Key starts with: {api_key[:10]}...")
            return True
        else:
            print("❌ API key is empty")
            return False
    else:
        print("❌ GOOGLE_MAPS_API_KEY not found in settings")
        return False


if __name__ == "__main__":
    print("🚀 Road Data Debug Script")
    print("=" * 50)
    
    # Check API key first
    if not check_api_key():
        print("❌ Cannot proceed without valid API key")
        sys.exit(1)
    
    # Debug road data
    debug_road_data()
    
    print("\n" + "=" * 50)
    print("🏁 Debug script completed") 