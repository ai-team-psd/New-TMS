#!/usr/bin/env python3
"""
Generate OpenAPI JSON without startup logs
"""
import os
import sys
import logging
import json
from pathlib import Path

# Suppress all logging during generation
logging.getLogger().setLevel(logging.CRITICAL)
os.environ['LOG_LEVEL'] = 'CRITICAL'
os.environ['ANPR_DATA_COLLECTION'] = 'false'

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

# Import and generate OpenAPI
try:
    import app.main
    openapi_dict = app.main.app.openapi()
    print(json.dumps(openapi_dict, indent=2))
except Exception as e:
    print(f"Error generating OpenAPI: {e}", file=sys.stderr)
    sys.exit(1)
