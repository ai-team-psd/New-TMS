#!/usr/bin/env python3
"""
Test script for the enhanced update_road_data function.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.tasks import update_road_data
from app.core.logger import app_logger

if __name__ == "__main__":
    print("🚀 Testing Enhanced update_road_data Function")
    print("=" * 60)
    
    try:
        # Call the enhanced function
        update_road_data()
        
        print("\n" + "=" * 60)
        print("🏁 Test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc() 