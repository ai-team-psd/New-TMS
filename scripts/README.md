# Development Scripts

This directory contains scripts to help with local development of the New-TMS project.

## Available Scripts

### Infrastructure Only Scripts

#### `dev-start.sh`
Starts only the infrastructure services (Docker containers):
- Database (PostgreSQL)
- Map Server (OpenStreetMap tiles)
- Adminer (Database admin)
- Mailcatcher (Email testing)
- Proxy (Traefik)

**Usage:**
```bash
./scripts/dev-start.sh
```

After running this script, you need to manually start:
- Backend: `cd backend && source .venv/bin/activate && fastapi run --reload app/main.py`
- Frontend: `cd frontend && npm run dev`

#### `dev-stop.sh`
Stops all Docker infrastructure services.

**Usage:**
```bash
./scripts/dev-stop.sh
```

### Complete Development Scripts

#### `local-start.sh` ⭐
**Recommended for full development**

Starts everything automatically:
- All infrastructure services (Docker)
- Backend (FastAPI) in background
- Frontend (React/Vite) in background

**Prerequisites:**
- Backend virtual environment created: `cd backend && uv sync`
- Frontend dependencies installed: `cd frontend && npm install`

**Usage:**
```bash
./scripts/local-start.sh
```

**Features:**
- ✅ Health checks for all services
- 📝 Automatic logging to `logs/` directory
- 🔄 Process monitoring and management
- 🛑 Graceful shutdown (Ctrl+C or 'q' + Enter)

#### `local-stop.sh`
Stops everything started by `local-start.sh`:
- Kills backend and frontend processes
- Stops Docker infrastructure
- Cleans up PID files and logs

**Usage:**
```bash
./scripts/local-stop.sh
```

## Service URLs

When development environment is running:

| Service | URL | Purpose |
|---------|-----|---------|
| Frontend | http://localhost:5173 | React development server |
| Backend | http://localhost:8000 | FastAPI development server |
| Backend API Docs | http://localhost:8000/docs | Interactive API documentation |
| Map Tiles | http://localhost:88/{z}/{x}/{y}.png | OpenStreetMap tile server |
| Database | localhost:5432 | PostgreSQL database |
| Adminer | http://localhost:8080 | Database administration |
| Mailcatcher | http://localhost:1080 | Email testing interface |
| Traefik Dashboard | http://localhost:8090 | Proxy dashboard |

## Development Workflow Recommendations

### Quick Development (Recommended)
```bash
# Start everything
./scripts/local-start.sh

# Develop your features...
# Logs are automatically captured

# Stop everything  
./scripts/local-stop.sh
```

### Manual Development
```bash
# Start infrastructure only
./scripts/dev-start.sh

# Start backend manually (in terminal 1)
cd backend
source .venv/bin/activate
fastapi run --reload app/main.py

# Start frontend manually (in terminal 2)
cd frontend
npm run dev

# Stop infrastructure when done
./scripts/dev-stop.sh
```

## Logging

### Automatic Logging (local-start.sh)
- Backend logs: `logs/backend.log`
- Frontend logs: `logs/frontend.log`
- Process IDs: `logs/backend.pid`, `logs/frontend.pid`

### View Logs
```bash
# Watch backend logs
tail -f logs/backend.log

# Watch frontend logs  
tail -f logs/frontend.log

# Watch Docker service logs
docker compose logs -f [service_name]
```

## Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Check what's using a port
netstat -tulpn | grep :5173
lsof -i :8000

# Kill processes using ports
./scripts/local-stop.sh
```

#### Services Won't Start
```bash
# Check prerequisites
cd backend && source .venv/bin/activate && python --version
cd frontend && npm list react

# Check Docker
docker compose ps
docker compose logs [service_name]
```

#### Database Connection Issues
```bash
# Test database
docker compose exec db pg_isready -U postgres

# Reset database
docker compose down db
docker volume rm new-tms_app-db-data
docker compose up -d db
```

#### Map Server Issues
```bash
# Check map server
curl -I http://localhost:88/tile/0/0/0.png

# View map logs (import may take time on first run)
docker compose logs -f map

# Reset map data
docker compose down map
docker volume rm new-tms_osm-data new-tms_osm-tiles
docker compose up -d map
```

## Script Development

All scripts are designed to:
- ✅ Check prerequisites before starting
- 🔍 Provide health checks and status monitoring  
- 📝 Log all output for debugging
- 🛑 Handle graceful shutdown
- 🧹 Clean up processes and files

### Adding New Scripts
Follow the existing patterns:
- Use `set -e` for error handling
- Provide clear status messages with emojis
- Include health checks for services
- Handle cleanup on exit
- Make scripts executable with `chmod +x`