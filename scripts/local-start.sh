#!/bin/bash

# New-TMS Complete Local Development Startup Script
# This script starts infrastructure services AND local backend/frontend

set -e

echo "🚀 Starting New-TMS Complete Local Development Environment"
echo "=========================================================="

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

# Function to check if required directories exist
check_prerequisites() {
    echo "🔍 Checking prerequisites..."
    
    if [[ ! -d "backend" ]]; then
        echo "❌ backend directory not found. Please run from project root."
        exit 1
    fi
    
    if [[ ! -d "frontend" ]]; then
        echo "❌ frontend directory not found. Please run from project root."
        exit 1
    fi
    
    if [[ ! -f "backend/.venv/bin/activate" ]]; then
        echo "❌ Backend virtual environment not found. Please run 'cd backend && uv sync' first."
        exit 1
    fi
    
    if [[ ! -d "frontend/node_modules" ]]; then
        echo "❌ Frontend node_modules not found. Please run 'cd frontend && npm install' first."
        exit 1
    fi
    
    echo "✅ Prerequisites check passed"
}

# Function to start infrastructure services
start_infrastructure() {
    echo "📦 Starting infrastructure services..."
    docker compose up -d db adminer mailcatcher map proxy
    
    echo ""
    echo "🔍 Checking infrastructure health..."
    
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
    
    echo "✅ Infrastructure services are ready!"
}

# Function to start backend
start_backend() {
    echo ""
    echo "🐍 Starting Backend (FastAPI)..."
    
    cd backend
    
    # Activate virtual environment and start FastAPI in background
    source .venv/bin/activate
    echo "   - Virtual environment activated"
    
    # Start FastAPI server in background
    nohup fastapi run --reload app/main.py > ../logs/backend.log 2>&1 &
    BACKEND_PID=$!
    echo $BACKEND_PID > ../logs/backend.pid
    
    cd ..
    
    # Wait for backend to start
    echo "⏳ Waiting for backend to start..."
    sleep 5
    
    if check_service "Backend" "http://localhost:8000/api/v1/utils/health-check/" 30; then
        echo "✅ Backend ready on port 8000"
    else
        echo "❌ Backend failed to start"
        echo "   Check logs: tail -f logs/backend.log"
        cleanup_and_exit
    fi
}

# Function to start frontend
start_frontend() {
    echo ""
    echo "⚛️  Starting Frontend (React + Vite)..."
    
    cd frontend
    
    # Start Vite dev server in background
    nohup npm run dev > ../logs/frontend.log 2>&1 &
    FRONTEND_PID=$!
    echo $FRONTEND_PID > ../logs/frontend.pid
    
    cd ..
    
    # Wait for frontend to start
    echo "⏳ Waiting for frontend to start..."
    sleep 10
    
    if check_service "Frontend" "http://localhost:5173" 30; then
        echo "✅ Frontend ready on port 5173"
    else
        echo "❌ Frontend failed to start"
        echo "   Check logs: tail -f logs/frontend.log"
        cleanup_and_exit
    fi
}

# Function to cleanup processes on exit
cleanup_and_exit() {
    echo ""
    echo "🧹 Cleaning up processes..."
    
    # Kill backend if running
    if [[ -f "logs/backend.pid" ]]; then
        BACKEND_PID=$(cat logs/backend.pid)
        if kill -0 $BACKEND_PID 2>/dev/null; then
            echo "   - Stopping backend (PID: $BACKEND_PID)"
            kill $BACKEND_PID
        fi
        rm -f logs/backend.pid
    fi
    
    # Kill frontend if running
    if [[ -f "logs/frontend.pid" ]]; then
        FRONTEND_PID=$(cat logs/frontend.pid)
        if kill -0 $FRONTEND_PID 2>/dev/null; then
            echo "   - Stopping frontend (PID: $FRONTEND_PID)"
            kill $FRONTEND_PID
        fi
        rm -f logs/frontend.pid
    fi
    
    # Stop Docker services
    echo "   - Stopping Docker services"
    docker compose down
    
    echo "✅ Cleanup completed"
    exit 1
}

# Function to create logs directory
setup_logging() {
    mkdir -p logs
    echo "📝 Logging setup complete (logs directory created)"
}

# Function to display running services
show_status() {
    echo ""
    echo "🎉 All services are running successfully!"
    echo ""
    echo "🌐 Service URLs:"
    echo "   • 🌍 Frontend:    http://localhost:5173"
    echo "   • 🔧 Backend:     http://localhost:8000"
    echo "   • 🗺️  Map Tiles:   http://localhost:88/{z}/{x}/{y}.png"
    echo "   • 🗄️  Database:    localhost:5432"
    echo "   • 📊 Adminer:     http://localhost:8080"
    echo "   • 📧 Mailcatcher: http://localhost:1080"
    echo "   • 🔀 Traefik:     http://localhost:8090"
    echo ""
    echo "📝 Logs:"
    echo "   • Backend:  tail -f logs/backend.log"
    echo "   • Frontend: tail -f logs/frontend.log"
    echo "   • Docker:   docker compose logs [service]"
    echo ""
    echo "🛑 To stop all services:"
    echo "   • Quick stop: ./scripts/local-stop.sh"
    echo "   • Manual:     kill \$(cat logs/*.pid) && docker compose down"
    echo ""
    echo "📊 Monitor services: docker compose ps"
}

# Function to monitor services and wait for user input
monitor_services() {
    echo "Press Ctrl+C to stop all services or 'q' + Enter to quit gracefully"
    echo ""
    
    # Set trap for cleanup on Ctrl+C
    trap cleanup_and_exit SIGINT SIGTERM
    
    # Monitor loop
    while true; do
        read -t 1 -n 1 input || continue
        if [[ $input == "q" ]] || [[ $input == "Q" ]]; then
            echo ""
            echo "🛑 Graceful shutdown requested..."
            cleanup_and_exit
            break
        fi
    done
}

# Main execution
main() {
    # Setup
    check_prerequisites
    setup_logging
    
    # Start services
    start_infrastructure
    start_backend
    start_frontend
    
    # Show status and monitor
    show_status
    monitor_services
}

# Run main function
main "$@"