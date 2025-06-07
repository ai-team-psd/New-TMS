#!/usr/bin/env python3
"""
Test script to verify traffic monitoring works with enum fix
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.tasks import monitor_amman_traffic

def test_traffic_monitoring():
    """Test traffic monitoring with enum fix"""
    print("🚦 Testing traffic monitoring with enum fix...")
    print("=" * 60)
    
    try:
        # Run traffic monitoring
        monitor_amman_traffic()
        print("\n✅ Traffic monitoring completed successfully!")
        print("✅ Enum fix resolved the database insertion error.")
        
    except Exception as e:
        print(f"\n❌ Traffic monitoring failed: {str(e)}")
        print("❌ There may be additional issues to resolve.")
        return False
    
    return True

if __name__ == "__main__":
    test_traffic_monitoring() 