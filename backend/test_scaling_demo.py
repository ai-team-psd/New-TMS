#!/usr/bin/env python3
"""
Scaling Demo for Traffic Management System

This script demonstrates the automatic scaling capabilities of the traffic monitoring system
for different road counts: 30, 100, 500, and 1000+ roads.
"""

import asyncio
import json
import sys
import time
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.new_api_request import TrafficMonitoringAPI


def generate_test_roads(count: int, city: str = "Amman") -> list:
    """Generate test roads for scaling demonstration."""
    
    # Base coordinates for different cities
    city_coords = {
        "Amman": {"lat_base": 31.9539, "lng_base": 35.9106, "spread": 0.1},
        "Riyadh": {"lat_base": 24.7136, "lng_base": 46.6753, "spread": 0.15},
        "Dubai": {"lat_base": 25.2048, "lng_base": 55.2708, "spread": 0.12},
        "Cairo": {"lat_base": 30.0444, "lng_base": 31.2357, "spread": 0.2}
    }
    
    coords = city_coords.get(city, city_coords["Amman"])
    roads = []
    
    for i in range(count):
        # Generate coordinates with some spread
        start_lat = coords["lat_base"] + (i % 20 - 10) * coords["spread"] / 20
        start_lng = coords["lng_base"] + (i % 15 - 7) * coords["spread"] / 15
        
        end_lat = start_lat + (0.01 if i % 2 == 0 else -0.01)
        end_lng = start_lng + (0.015 if i % 3 == 0 else -0.015)
        
        road = {
            "name": f"{city} Highway {i+1:03d}",
            "start": f"{start_lat:.6f},{start_lng:.6f}",
            "end": f"{end_lat:.6f},{end_lng:.6f}"
        }
        roads.append(road)
    
    return roads


async def test_scaling_scenario(road_count: int, scenario_name: str):
    """Test a specific scaling scenario."""
    print(f"\n{'='*80}")
    print(f"🚀 SCALING TEST: {scenario_name}")
    print(f"📊 Testing with {road_count} roads")
    print(f"{'='*80}")
    
    # Generate test roads
    test_roads = generate_test_roads(road_count)
    
    # Create API instance
    api = TrafficMonitoringAPI()
    
    # Run the scalable monitoring
    start_time = time.time()
    
    try:
        result = await api.monitor_roads_at_scale(test_roads)
        
        execution_time = time.time() - start_time
        
        # Display results
        print(f"\n✅ {scenario_name} COMPLETED SUCCESSFULLY!")
        print(f"⏱️  Execution Time: {execution_time:.2f} seconds")
        print(f"📈 Strategy Used: {result['scaling_strategy']['name']}")
        print(f"🔧 API Calls Used: {result['api_calls_used']}")
        print(f"🎯 API Efficiency: {result['scaling_metrics']['api_efficiency_percentage']:.1f}%")
        print(f"⚡ Roads/Second: {result['scaling_metrics']['roads_per_second']:.1f}")
        print(f"💰 Estimated Cost: ${result['scaling_metrics']['estimated_cost_usd']:.4f}")
        print(f"🚦 Jammed Roads: {result['jammed_roads']}/{result['total_roads']}")
        
        # Display performance insights
        print(f"\n💡 Performance Insights:")
        for insight in result['performance_insights']:
            print(f"   {insight}")
        
        # Display traffic summary
        print(f"\n📊 Traffic Summary:")
        for level, count in result['traffic_summary'].items():
            if count > 0:
                print(f"   {level}: {count} roads")
        
        # Display worst jams (if any)
        if result['worst_jams']:
            print(f"\n🚨 Worst Traffic Jams:")
            for jam in result['worst_jams'][:3]:  # Show top 3
                print(f"   • {jam['road_name']}: {jam['delay_percentage']:.1f}% delay ({jam['traffic_level']})")
        
        return {
            "scenario": scenario_name,
            "road_count": road_count,
            "success": True,
            "execution_time": execution_time,
            "api_calls": result['api_calls_used'],
            "strategy": result['scaling_strategy']['name'],
            "efficiency": result['scaling_metrics']['api_efficiency_percentage'],
            "cost": result['scaling_metrics']['estimated_cost_usd']
        }
        
    except Exception as e:
        execution_time = time.time() - start_time
        print(f"\n❌ {scenario_name} FAILED!")
        print(f"⚠️  Error: {str(e)}")
        print(f"⏱️  Time before failure: {execution_time:.2f} seconds")
        
        return {
            "scenario": scenario_name,
            "road_count": road_count,
            "success": False,
            "execution_time": execution_time,
            "error": str(e)
        }


async def run_comprehensive_scaling_demo():
    """Run comprehensive scaling demonstration."""
    
    print("🌟 TRAFFIC MANAGEMENT SYSTEM - SCALING DEMONSTRATION")
    print("=" * 80)
    print("This demo tests the automatic scaling capabilities of the TMS")
    print("for different road counts and scenarios.")
    print("=" * 80)
    
    # Define scaling scenarios
    scenarios = [
        (30, "Small Scale - City District"),
        (100, "Medium Scale - City-wide"),
        (500, "Large Scale - Metropolitan Area"),
        (1000, "Enterprise Scale - Multi-City Region")
    ]
    
    results = []
    total_start_time = time.time()
    
    for road_count, scenario_name in scenarios:
        try:
            result = await test_scaling_scenario(road_count, scenario_name)
            results.append(result)
            
            # Brief pause between scenarios
            await asyncio.sleep(2)
            
        except KeyboardInterrupt:
            print("\n⚠️ Demo interrupted by user")
            break
        except Exception as e:
            print(f"\n❌ Scenario failed: {str(e)}")
            results.append({
                "scenario": scenario_name,
                "road_count": road_count,
                "success": False,
                "error": str(e)
            })
    
    total_execution_time = time.time() - total_start_time
    
    # Display comprehensive summary
    print(f"\n{'='*80}")
    print("📋 COMPREHENSIVE SCALING DEMO SUMMARY")
    print(f"{'='*80}")
    print(f"⏱️  Total Demo Time: {total_execution_time:.2f} seconds")
    print(f"🧪 Scenarios Tested: {len(results)}")
    print(f"✅ Successful: {sum(1 for r in results if r.get('success', False))}")
    print(f"❌ Failed: {sum(1 for r in results if not r.get('success', False))}")
    
    print(f"\n📊 DETAILED RESULTS:")
    print(f"{'Scenario':<30} {'Roads':<8} {'Time':<8} {'API Calls':<10} {'Strategy':<25} {'Efficiency':<10} {'Cost':<10}")
    print("-" * 110)
    
    total_roads = 0
    total_api_calls = 0
    total_cost = 0.0
    
    for result in results:
        if result.get('success', False):
            total_roads += result['road_count']
            total_api_calls += result['api_calls']
            total_cost += result['cost']
            
            print(f"{result['scenario']:<30} {result['road_count']:<8} {result['execution_time']:<8.2f} "
                  f"{result['api_calls']:<10} {result['strategy']:<25} {result['efficiency']:<10.1f}% "
                  f"${result['cost']:<10.4f}")
        else:
            print(f"{result['scenario']:<30} {result['road_count']:<8} FAILED   "
                  f"Error: {result.get('error', 'Unknown')[:50]}")
    
    if total_roads > 0:
        print("-" * 110)
        print(f"{'TOTALS':<30} {total_roads:<8} {'N/A':<8} {total_api_calls:<10} {'Mixed':<25} "
              f"{'N/A':<10} ${total_cost:<10.4f}")
    
    # Performance recommendations
    print(f"\n🎯 SCALING RECOMMENDATIONS:")
    
    successful_results = [r for r in results if r.get('success', False)]
    if successful_results:
        avg_efficiency = sum(r['efficiency'] for r in successful_results) / len(successful_results)
        max_roads_tested = max(r['road_count'] for r in successful_results)
        
        if avg_efficiency > 80:
            print("   ✅ Excellent scaling performance across all scenarios")
        elif avg_efficiency > 60:
            print("   ✅ Good scaling performance - consider optimizations for large scale")
        else:
            print("   ⚠️ Scaling performance needs improvement - implement caching and optimization")
        
        if max_roads_tested >= 1000:
            print("   🏢 System ready for enterprise deployment")
        elif max_roads_tested >= 500:
            print("   🏙️ System ready for large-scale city deployment")
        else:
            print("   🏘️ System suitable for district-level deployment")
        
        if total_cost < 0.1:
            print("   💚 Very cost-effective API usage")
        elif total_cost < 1.0:
            print("   💡 Reasonable API costs - monitor for production")
        else:
            print("   💰 High API costs - implement caching strategy")
    
    print(f"\n🌟 Demo completed! The TMS scaling system is ready for production deployment.")
    print(f"📈 Tested road counts: {', '.join(str(r['road_count']) for r in results)}")
    print(f"🚀 Next steps: Deploy with your actual road network data!")


if __name__ == "__main__":
    print("Starting Traffic Management System Scaling Demo...")
    asyncio.run(run_comprehensive_scaling_demo()) 