#!/bin/bash

# New-TMS Local Development Startup Script
# This script starts the infrastructure services including the map container

set -e

echo "🚀 Starting New-TMS Local Development Environment"
echo "=================================================="

# Function to check if a service is healthy
check_service() {
    local name=$1
    local url=$2
    local timeout=${3:-30}
    
    echo "⏳ Waiting for $name to be ready..."
    for i in $(seq 1 $timeout); do
        if curl -s "$url" >/dev/null 2>&1; then
            echo "✅ $name is ready"
            return 0
        fi
        sleep 1
    done
    echo "❌ $name failed to start within $timeout seconds"
    return 1
}

# Function to check database health using Docker health check
check_database() {
    local timeout=${1:-60}
    
    echo "⏳ Waiting for Database to be ready..."
    for i in $(seq 1 $timeout); do
        if docker compose exec -T db pg_isready -U postgres >/dev/null 2>&1; then
            echo "✅ Database is ready"
            return 0
        fi
        sleep 1
    done
    echo "❌ Database failed to start within $timeout seconds"
    return 1
}

# Start infrastructure services
echo "📦 Starting infrastructure services..."
docker compose up -d db adminer mailcatcher map proxy

echo ""
echo "🔍 Checking service health..."

# Check database
if check_database 60; then
    echo "   - PostgreSQL ready on port 5432"
else
    echo "   - Database startup failed"
    exit 1
fi

# Check map server (may take longer on first startup)
if check_service "Map Server" "http://localhost:88/tile/0/0/0.png" 60; then
    echo "   - Map server ready on port 88"
else
    echo "   - Map server startup failed or still initializing"
    echo "   - Check logs: docker compose logs map"
fi

# Check adminer
if check_service "Adminer" "http://localhost:8080" 10; then
    echo "   - Adminer ready on port 8080"
fi

# Check mailcatcher
if check_service "Mailcatcher" "http://localhost:1080" 10; then
    echo "   - Mailcatcher ready on port 1080"
fi

# Check proxy
if check_service "Traefik" "http://localhost:8090" 10; then
    echo "   - Traefik dashboard ready on port 8090"
fi

echo ""
echo "🎉 Infrastructure services are ready!"
echo ""
echo "Next steps:"
echo "1. Start backend:  cd backend && source .venv/bin/activate && fastapi run --reload app/main.py"
echo "2. Start frontend: cd frontend && npm run dev"
echo ""
echo "🌐 Service URLs:"
echo "   • Frontend:    http://localhost:5173"
echo "   • Backend:     http://localhost:8000"
echo "   • Map Tiles:   http://localhost:88/{z}/{x}/{y}.png"
echo "   • Database:    localhost:5432"
echo "   • Adminer:     http://localhost:8080"
echo "   • Mailcatcher: http://localhost:1080"
echo "   • Traefik:     http://localhost:8090"
echo ""
echo "📊 Monitor services: docker compose ps"
echo "📝 View logs:       docker compose logs [service]"
echo "🛑 Stop services:   docker compose down"