#! /usr/bin/env bash

set -e
set -x

cd backend
python ../scripts/generate_openapi.py > ../openapi.json 2>/dev/null || python -c "
import os
import logging
logging.getLogger().setLevel(logging.CRITICAL)
os.environ['LOG_LEVEL'] = 'CRITICAL'
import app.main
import json
print(json.dumps(app.main.app.openapi(), indent=2))
" > ../openapi.json
cd ..
mv openapi.json frontend/
cd frontend
npm run generate-client
npx biome format --write ./src/client
