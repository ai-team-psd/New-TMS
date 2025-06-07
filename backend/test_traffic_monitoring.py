#!/usr/bin/env python3
"""
Test script for traffic monitoring functionality.
This script tests the traffic monitoring function to ensure it works correctly
after the database schema fixes.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.tasks import monitor_amman_traffic
from app.core.logger import app_logger

def test_traffic_monitoring():
    """Test the traffic monitoring function."""
    try:
        app_logger.info("🧪 Testing traffic monitoring function...")
        
        # Run the traffic monitoring function
        monitor_amman_traffic()
        
        app_logger.info("✅ Traffic monitoring test completed successfully!")
        return True
        
    except Exception as e:
        app_logger.error(f"❌ Traffic monitoring test failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_traffic_monitoring()
    sys.exit(0 if success else 1) 