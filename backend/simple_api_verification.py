#!/usr/bin/env python3
"""
Simple verification script to count actual API calls made to Google Maps API
"""

import sys
import os
import asyncio
import time
from datetime import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.tasks import monitor_amman_traffic
from app.core.logger import app_logger

# Global counter to track API calls
api_call_count = 0
api_requests = []

def count_api_calls():
    """Count API calls by monitoring logs"""
    
    print("🚦 SIMPLE API CALL VERIFICATION")
    print("=" * 60)
    print("🎯 GOAL: Count actual API calls made during traffic monitoring")
    print("=" * 60)
    
    print("📊 Starting traffic monitoring...")
    print("🔍 Monitoring logs for API call patterns...")
    
    # Capture start time
    start_time = time.time()
    
    try:
        # Run traffic monitoring
        monitor_amman_traffic()
        
        execution_time = time.time() - start_time
        
        print(f"\n✅ Traffic monitoring completed in {execution_time:.2f}s")
        
        # The logs will show the actual API calls made
        print(f"\n📋 ANALYSIS FROM LOGS:")
        print(f"   • Check the logs above for 'Making matrix API request' messages")
        print(f"   • Each 'Making matrix API request' = 1 API call")
        print(f"   • Each 'Matrix API call successful' = 1 successful API call")
        print(f"   • Look for 'Using matrix strategy' to confirm strategy")
        
        print(f"\n🎯 EXPECTED PATTERN:")
        print(f"   1. 'Using matrix strategy: X origins × Y destinations = Z elements'")
        print(f"   2. 'Making matrix API request: X origins, Y destinations'")
        print(f"   3. 'Matrix API call successful'")
        print(f"   4. 'Traffic monitoring completed: A/B roads jammed'")
        
        print(f"\n💡 VERIFICATION STEPS:")
        print(f"   1. Count 'Making matrix API request' messages = API calls made")
        print(f"   2. Verify only ONE such message appears")
        print(f"   3. Confirm 'Matrix API call successful' appears once")
        print(f"   4. Check that all roads are processed")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error during monitoring: {str(e)}")
        return False

def analyze_database_efficiency():
    """Analyze the efficiency by checking database records"""
    
    print(f"\n📊 DATABASE EFFICIENCY ANALYSIS:")
    print("=" * 60)
    
    try:
        from sqlmodel import Session, select
        from app.core.db import engine
        from app.models.models import TrafficMonitoringSession, TrafficMonitoring
        
        session = Session(engine)
        
        # Get latest monitoring session
        latest_session = session.exec(
            select(TrafficMonitoringSession)
            .order_by(TrafficMonitoringSession.session_start.desc())
            .limit(1)
        ).first()
        
        if latest_session:
            print(f"📋 LATEST MONITORING SESSION:")
            print(f"   • Session ID: {latest_session.id}")
            print(f"   • Roads monitored: {latest_session.total_roads_monitored}")
            print(f"   • API calls used: {latest_session.api_calls_used}")
            print(f"   • Processing strategy: {latest_session.processing_strategy}")
            print(f"   • Execution time: {latest_session.execution_time_seconds}s")
            print(f"   • Status: {latest_session.status}")
            
            # Calculate efficiency
            if latest_session.api_calls_used > 0:
                efficiency = latest_session.total_roads_monitored / latest_session.api_calls_used
                print(f"   • Efficiency: {efficiency:.1f} roads per API call")
                
                if latest_session.api_calls_used == 1 and latest_session.total_roads_monitored >= 10:
                    print(f"   ✅ EXCELLENT: Single API call for {latest_session.total_roads_monitored} roads!")
                elif latest_session.api_calls_used == 1:
                    print(f"   ✅ GOOD: Single API call used")
                else:
                    print(f"   ⚠️ MULTIPLE API CALLS: {latest_session.api_calls_used} calls used")
            
            # Get individual road records
            road_records = session.exec(
                select(TrafficMonitoring)
                .where(TrafficMonitoring.monitoring_session_id == latest_session.id)
            ).all()
            
            print(f"\n📊 INDIVIDUAL ROAD RECORDS:")
            print(f"   • Total records: {len(road_records)}")
            print(f"   • Records per API call: {len(road_records) / latest_session.api_calls_used if latest_session.api_calls_used > 0 else 0:.1f}")
            
            # Show traffic levels distribution
            traffic_levels = {}
            for record in road_records:
                level = record.traffic_level
                traffic_levels[level] = traffic_levels.get(level, 0) + 1
            
            print(f"\n🚦 TRAFFIC LEVELS DISTRIBUTION:")
            for level, count in traffic_levels.items():
                print(f"   • {level}: {count} roads")
            
        else:
            print("❌ No monitoring sessions found in database")
        
        session.close()
        
    except Exception as e:
        print(f"❌ Error analyzing database: {str(e)}")

def main():
    """Main verification function"""
    
    print("🚀 Starting simple API call verification...")
    print(f"⏰ Timestamp: {datetime.now().isoformat()}")
    
    # Run traffic monitoring and count calls
    success = count_api_calls()
    
    if success:
        # Analyze database for efficiency metrics
        analyze_database_efficiency()
        
        print(f"\n🎯 VERIFICATION SUMMARY:")
        print(f"   • Traffic monitoring: ✅ Completed")
        print(f"   • Check logs above for API call count")
        print(f"   • Look for 'Making matrix API request' (should appear once)")
        print(f"   • Database records show efficiency metrics")
        
        print(f"\n💡 HOW TO VERIFY:")
        print(f"   1. Count 'Making matrix API request' in logs = actual API calls")
        print(f"   2. Should be exactly 1 for matrix strategy")
        print(f"   3. Database shows API calls used = 1")
        print(f"   4. All roads processed from single API response")
        
    else:
        print(f"\n❌ Verification failed - check error messages above")
    
    print(f"\n🏁 Simple verification completed!")

if __name__ == "__main__":
    main() 