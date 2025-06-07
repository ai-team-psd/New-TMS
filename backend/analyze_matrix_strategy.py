#!/usr/bin/env python3
"""
Analyze the matrix strategy logic to understand how 14 roads
are processed with a single API call.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlmodel import Session, select
from app.core.db import engine
from app.models.models import Roads
from app.new_api_request import TrafficMonitoringAPI

def analyze_matrix_strategy():
    """Analyze how the matrix strategy works with actual database roads"""
    
    print("🔍 MATRIX STRATEGY ANALYSIS")
    print("=" * 60)
    
    # Get roads from database
    session = Session(engine)
    try:
        roads = session.exec(select(Roads)).all()
        print(f"📊 Total roads in database: {len(roads)}")
        
        if len(roads) == 0:
            print("❌ No roads found in database")
            return
        
        # Convert to format expected by API
        roads_list = []
        for road in roads:
            roads_list.append({
                "name": road.road_name,
                "start": road.start_location,
                "end": road.end_location
            })
        
        # Limit to 14 roads for analysis
        test_roads = roads_list[:14]
        print(f"🎯 Analyzing first {len(test_roads)} roads")
        
        # Analyze locations
        traffic_api = TrafficMonitoringAPI()
        unique_origins, unique_destinations, strategy = traffic_api._analyze_locations(test_roads)
        
        print(f"\n📍 LOCATION ANALYSIS:")
        print(f"   • Total roads: {len(test_roads)}")
        print(f"   • All origins: {len([road['start'] for road in test_roads])}")
        print(f"   • Unique origins: {len(unique_origins)}")
        print(f"   • All destinations: {len([road['end'] for road in test_roads])}")
        print(f"   • Unique destinations: {len(unique_destinations)}")
        
        print(f"\n🗺️ UNIQUE ORIGINS ({len(unique_origins)}):")
        for i, origin in enumerate(unique_origins, 1):
            print(f"   {i:2d}. {origin}")
        
        print(f"\n🎯 UNIQUE DESTINATIONS ({len(unique_destinations)}):")
        for i, dest in enumerate(unique_destinations, 1):
            print(f"   {i:2d}. {dest}")
        
        # Calculate matrix
        matrix_elements = len(unique_origins) * len(unique_destinations)
        print(f"\n📊 MATRIX CALCULATION:")
        print(f"   • Matrix size: {len(unique_origins)} × {len(unique_destinations)}")
        print(f"   • Total elements: {matrix_elements}")
        print(f"   • API limit: 625 elements")
        print(f"   • Within limit: {'✅ YES' if matrix_elements <= 625 else '❌ NO'}")
        print(f"   • Origins limit: {len(unique_origins)} ≤ 25 = {'✅ YES' if len(unique_origins) <= 25 else '❌ NO'}")
        print(f"   • Destinations limit: {len(unique_destinations)} ≤ 25 = {'✅ YES' if len(unique_destinations) <= 25 else '❌ NO'}")
        
        print(f"\n🎯 STRATEGY SELECTION:")
        print(f"   • Selected strategy: {strategy}")
        print(f"   • Expected API calls: {1 if strategy == 'matrix' else len(test_roads)}")
        print(f"   • Efficiency: {len(test_roads)} roads / {1 if strategy == 'matrix' else len(test_roads)} calls = {len(test_roads) if strategy == 'matrix' else 1:.1f} roads per call")
        
        # Show how roads map to matrix elements
        if strategy == "matrix":
            print(f"\n🗺️ ROAD-TO-MATRIX MAPPING:")
            print(f"   Each road maps to a specific matrix element:")
            
            # Create coordinate to index mapping
            origin_map = {coord: idx for idx, coord in enumerate(unique_origins)}
            dest_map = {coord: idx for idx, coord in enumerate(unique_destinations)}
            
            for i, road in enumerate(test_roads):
                origin_idx = origin_map[road["start"]]
                dest_idx = dest_map[road["end"]]
                element_idx = origin_idx * len(unique_destinations) + dest_idx
                print(f"   {i+1:2d}. {road['name'][:30]:30} -> Matrix[{origin_idx:2d},{dest_idx:2d}] = Element #{element_idx:3d}")
        
        # Efficiency comparison
        print(f"\n⚡ EFFICIENCY COMPARISON:")
        matrix_calls = 1
        individual_calls = len(test_roads)
        savings = individual_calls - matrix_calls
        savings_percent = (savings / individual_calls) * 100
        
        print(f"   • Matrix strategy: {matrix_calls} API call")
        print(f"   • Individual strategy: {individual_calls} API calls")
        print(f"   • API calls saved: {savings} ({savings_percent:.1f}% reduction)")
        print(f"   • Cost savings: ~{savings * 0.005:.3f} USD per monitoring session")
        
        # Monthly savings calculation
        sessions_per_day = 24  # Hourly monitoring
        sessions_per_month = sessions_per_day * 30
        monthly_savings = savings * sessions_per_month * 0.005
        
        print(f"\n💰 MONTHLY COST ANALYSIS:")
        print(f"   • Monitoring sessions per month: {sessions_per_month}")
        print(f"   • Matrix strategy cost: ${matrix_calls * sessions_per_month * 0.005:.2f}")
        print(f"   • Individual strategy cost: ${individual_calls * sessions_per_month * 0.005:.2f}")
        print(f"   • Monthly savings: ${monthly_savings:.2f}")
        
        return {
            "total_roads": len(test_roads),
            "unique_origins": len(unique_origins),
            "unique_destinations": len(unique_destinations),
            "matrix_elements": matrix_elements,
            "strategy": strategy,
            "api_calls_needed": 1 if strategy == "matrix" else len(test_roads),
            "efficiency": len(test_roads) if strategy == "matrix" else 1,
            "monthly_savings": monthly_savings
        }
        
    finally:
        session.close()

def show_actual_roads_data():
    """Show the actual roads data from database"""
    
    print("\n📋 ACTUAL ROADS DATA FROM DATABASE:")
    print("=" * 60)
    
    session = Session(engine)
    try:
        roads = session.exec(select(Roads).limit(14)).all()
        
        if not roads:
            print("❌ No roads found in database")
            return
        
        print(f"📊 Showing first {len(roads)} roads:")
        
        for i, road in enumerate(roads, 1):
            print(f"\n{i:2d}. {road.road_name}")
            print(f"    Start: {road.start_location}")
            print(f"    End:   {road.end_location}")
            print(f"    Distance: {road.distance}")
            print(f"    Duration: {road.duration}")
        
        # Check for duplicate coordinates
        origins = [road.start_location for road in roads]
        destinations = [road.end_location for road in roads]
        
        unique_origins = list(set(origins))
        unique_destinations = list(set(destinations))
        
        print(f"\n📊 COORDINATE ANALYSIS:")
        print(f"   • Total origins: {len(origins)}")
        print(f"   • Unique origins: {len(unique_origins)}")
        print(f"   • Origin deduplication: {len(origins) - len(unique_origins)} duplicates removed")
        print(f"   • Total destinations: {len(destinations)}")
        print(f"   • Unique destinations: {len(unique_destinations)}")
        print(f"   • Destination deduplication: {len(destinations) - len(unique_destinations)} duplicates removed")
        
        # Show duplicate analysis
        if len(origins) != len(unique_origins):
            print(f"\n🔍 DUPLICATE ORIGINS FOUND:")
            origin_counts = {}
            for origin in origins:
                origin_counts[origin] = origin_counts.get(origin, 0) + 1
            
            for origin, count in origin_counts.items():
                if count > 1:
                    print(f"   • {origin}: used {count} times")
        
        if len(destinations) != len(unique_destinations):
            print(f"\n🔍 DUPLICATE DESTINATIONS FOUND:")
            dest_counts = {}
            for dest in destinations:
                dest_counts[dest] = dest_counts.get(dest, 0) + 1
            
            for dest, count in dest_counts.items():
                if count > 1:
                    print(f"   • {dest}: used {count} times")
        
    finally:
        session.close()

if __name__ == "__main__":
    print("🚀 Starting matrix strategy analysis...")
    
    # Show actual roads data
    show_actual_roads_data()
    
    # Analyze matrix strategy
    result = analyze_matrix_strategy()
    
    if result:
        print(f"\n🎯 SUMMARY:")
        print(f"   • Strategy: {result['strategy']}")
        print(f"   • Efficiency: {result['efficiency']:.1f} roads per API call")
        print(f"   • Monthly savings: ${result['monthly_savings']:.2f}")
        print(f"   • Matrix optimization: {'✅ ACTIVE' if result['strategy'] == 'matrix' else '❌ NOT USED'}")
    
    print("\n🏁 Analysis completed!") 