# Local Development Setup with Map Container

This guide explains how to properly set up the New-TMS project for local development, including the OpenStreetMap tile server.

## Quick Start

### 1. Start Infrastructure Services (Docker)

```bash
# Start all required infrastructure containers
docker compose up -d db adminer mailcatcher map proxy

# Verify all services are running
docker compose ps
```

### 2. Start Backend (Local)

```bash
cd backend
source .venv/bin/activate
fastapi run --reload app/main.py
```

### 3. Start Frontend (Local)

```bash
cd frontend
npm run dev
```

## Service Overview

| Service | Type | Port | URL | Purpose |
|---------|------|------|-----|---------|
| Database | Docker | 5432 | `localhost:5432` | PostgreSQL database |
| Map Server | Docker | 88 | `localhost:88` | OpenStreetMap tiles |
| Adminer | Docker | 8080 | `localhost:8080` | Database admin |
| Mailcatcher | Docker | 1080/1025 | `localhost:1080` | Email testing |
| Proxy | Docker | 80/8090 | `localhost:8090` | Traefik dashboard |
| Backend | Local | 8000 | `localhost:8000` | FastAPI development server |
| Frontend | Local | 5173 | `localhost:5173` | Vite development server |

## Map Server Configuration

### Tile Server Details
- **URL Pattern**: `http://localhost:88/{z}/{x}/{y}.png`
- **Data**: Jordan OpenStreetMap data (29.9MB)
- **Default Center**: `[31.9454, 35.9284]` (Jordan coordinates)
- **Default Zoom**: 8
- **Coordinate System**: WGS84

### Frontend Map Integration

```typescript
import { MapContainer, TileLayer } from 'react-leaflet'

function TrafficMap() {
  return (
    <div className="rtl-dir-ltr"> {/* Force LTR for maps */}
      <MapContainer 
        center={[31.9454, 35.9284]} 
        zoom={8}
        style={{ height: '400px', width: '100%' }}
      >
        <TileLayer 
          url="http://localhost:88/{z}/{x}/{y}.png"
          attribution="© OpenStreetMap contributors"
        />
        {/* Your map markers and overlays */}
      </MapContainer>
    </div>
  )
}
```

## Development Workflow

### Starting Development Session

```bash
# 1. Start infrastructure
docker compose up -d db adminer mailcatcher map proxy

# 2. Verify services are healthy
curl http://localhost:5432 2>/dev/null && echo "✅ Database ready"
curl -I http://localhost:88/tile/0/0/0.png 2>/dev/null && echo "✅ Map server ready"
curl http://localhost:8080 2>/dev/null && echo "✅ Adminer ready"

# 3. Start backend in one terminal
cd backend && source .venv/bin/activate && fastapi run --reload app/main.py

# 4. Start frontend in another terminal  
cd frontend && npm run dev
```

### Stopping Development Session

```bash
# Stop local services (Ctrl+C in terminals)
# Stop Docker infrastructure
docker compose down

# Or keep database running for next session
docker compose stop map adminer mailcatcher proxy
```

## Map Server Management

### First Time Setup
The map container will automatically import Jordan OSM data on first run. This may take several minutes.

### Monitoring Map Import Progress
```bash
# Watch map container logs during initial import
docker compose logs -f map
```

### Map Server Health Check
```bash
# Test tile server is responding
curl -I http://localhost:88/tile/0/0/0.png

# Expected response: HTTP/1.1 200 OK
```

### Regenerating Map Data
```bash
# Stop and remove map container with data
docker compose down map
docker volume rm new-tms_osm-data new-tms_osm-tiles

# Restart map service (will re-import data)
docker compose up -d map
```

## Environment Variables

Ensure your `.env` file includes:

```env
# Map server is not configurable via env vars
# All configuration is in docker-compose.override.yml

# Database connection (for backend)
POSTGRES_SERVER=localhost
POSTGRES_PORT=5432
POSTGRES_DB=app
POSTGRES_USER=postgres
POSTGRES_PASSWORD=changethis

# Backend CORS (must include frontend URL)
BACKEND_CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

## Troubleshooting

### Map Container Won't Start
```bash
# Check if port 88 is in use
netstat -tulpn | grep :88

# Check container logs
docker compose logs map

# Rebuild map container
docker compose build map --no-cache
```

### Frontend Can't Connect to Map
1. Verify map server is running: `curl -I http://localhost:88/tile/0/0/0.png`
2. Check CORS headers in browser dev tools
3. Ensure TileLayer URL uses correct port (88, not 8080)

### Database Connection Issues
```bash
# Test database connection
docker compose exec db psql -U postgres -d app -c "SELECT 1;"

# Reset database
docker compose down db
docker volume rm new-tms_app-db-data
docker compose up -d db
```

## Performance Tips

### Map Server Optimization
The map container is configured with:
- **Cache**: 4GB RAM for osm2pgsql
- **Threads**: 24 for parallel processing  
- **Shared Memory**: 2GB for PostgreSQL
- **CORS**: Enabled for frontend access

### Development Tips
1. Keep map container running between sessions (slow to restart)
2. Use `docker compose up -d` for infrastructure services
3. Run backend/frontend locally for hot reload
4. Monitor resource usage during map tile generation

## Integration with IDE

### VS Code Configuration
Add to `.vscode/settings.json`:
```json
{
  "typescript.preferences.includePackageJsonAutoImports": "on",
  "eslint.workingDirectories": ["frontend"],
  "python.defaultInterpreterPath": "./backend/.venv/bin/python"
}
```

### Port Forwarding (if using remote development)
```bash
# Forward all development ports
ssh -L 5173:localhost:5173 \
    -L 8000:localhost:8000 \
    -L 88:localhost:88 \
    -L 5432:localhost:5432 \
    your-remote-server
```

This setup provides a complete local development environment with the OpenStreetMap tile server integrated as part of the infrastructure services.