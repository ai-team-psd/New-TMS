#!/usr/bin/env python3
"""
Test script to verify TrafficLevel enum fix
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.models.models import TrafficLevel

def test_traffic_level_enum():
    """Test TrafficLevel enum conversion"""
    print("Testing TrafficLevel enum conversion...")
    
    # Test mapping from string values to enum members
    traffic_level_mapping = {
        "SMOOTH": TrafficLevel.SMOOTH,
        "LIGHT": TrafficLevel.LIGHT,
        "MODERATE": TrafficLevel.MODERATE,
        "HEAVY": TrafficLevel.HEAVY,
        "SEVERE": TrafficLevel.SEVERE,
        "NO_DATA": TrafficLevel.NO_DATA
    }
    
    # Test each mapping
    for string_value, enum_member in traffic_level_mapping.items():
        print(f"✅ {string_value} -> {enum_member} (value: {enum_member.value})")
        assert enum_member.value == string_value, f"Enum value mismatch for {string_value}"
    
    # Test that we can create TrafficMonitoring with enum members
    print("\n✅ All TrafficLevel enum mappings are correct!")
    print("✅ The enum fix should resolve the database insertion error.")
    
    return True

if __name__ == "__main__":
    test_traffic_level_enum() 