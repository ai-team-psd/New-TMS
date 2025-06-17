#!/bin/bash

# New-TMS Complete Local Development Stop Script
# This script stops ALL services (infrastructure, backend, frontend)

set -e

echo "🛑 Stopping New-TMS Complete Local Development Environment"
echo "=========================================================="

# Function to stop process by PID file
stop_process() {
    local service_name=$1
    local pid_file=$2
    
    if [[ -f "$pid_file" ]]; then
        local pid=$(cat "$pid_file")
        if kill -0 $pid 2>/dev/null; then
            echo "   - Stopping $service_name (PID: $pid)"
            kill $pid
            sleep 2
            # Force kill if still running
            if kill -0 $pid 2>/dev/null; then
                echo "   - Force killing $service_name"
                kill -9 $pid
            fi
        else
            echo "   - $service_name process not running"
        fi
        rm -f "$pid_file"
    else
        echo "   - No $service_name PID file found"
    fi
}

# Function to stop processes by name (fallback)
stop_by_name() {
    local process_name=$1
    local pids=$(pgrep -f "$process_name" 2>/dev/null || true)
    
    if [[ -n "$pids" ]]; then
        echo "   - Found $process_name processes: $pids"
        echo $pids | xargs kill 2>/dev/null || true
        sleep 2
        # Force kill any remaining
        local remaining=$(pgrep -f "$process_name" 2>/dev/null || true)
        if [[ -n "$remaining" ]]; then
            echo "   - Force killing remaining $process_name processes"
            echo $remaining | xargs kill -9 2>/dev/null || true
        fi
    fi
}

echo "🔍 Checking current service status..."

# Show current Docker status
echo ""
echo "📦 Docker services:"
docker compose ps 2>/dev/null || echo "   - No Docker services running"

# Show current local processes
echo ""
echo "🔍 Local processes:"
if [[ -f "logs/backend.pid" ]]; then
    backend_pid=$(cat logs/backend.pid)
    if kill -0 $backend_pid 2>/dev/null; then
        echo "   - Backend running (PID: $backend_pid)"
    else
        echo "   - Backend PID file exists but process not running"
    fi
else
    echo "   - No backend PID file found"
fi

if [[ -f "logs/frontend.pid" ]]; then
    frontend_pid=$(cat logs/frontend.pid)
    if kill -0 $frontend_pid 2>/dev/null; then
        echo "   - Frontend running (PID: $frontend_pid)"
    else
        echo "   - Frontend PID file exists but process not running"
    fi
else
    echo "   - No frontend PID file found"
fi

echo ""
echo "🛑 Stopping local services..."

# Stop backend
echo "🐍 Stopping Backend..."
stop_process "Backend" "logs/backend.pid"

# Stop frontend  
echo "⚛️  Stopping Frontend..."
stop_process "Frontend" "logs/frontend.pid"

# Fallback: stop by process name
echo ""
echo "🧹 Cleaning up any remaining processes..."
stop_by_name "fastapi.*app/main.py"
stop_by_name "npm run dev"
stop_by_name "vite.*--port 5173"

echo ""
echo "🐳 Stopping Docker infrastructure..."
docker compose down

echo ""
echo "🧹 Cleaning up log files..."
rm -f logs/*.pid

# Optional: show final status
echo ""
echo "📊 Final status check..."
echo ""
echo "Docker services:"
docker compose ps 2>/dev/null || echo "   - All Docker services stopped"

echo ""
echo "Local processes:"
local fastapi_procs=$(pgrep -f "fastapi.*app/main.py" 2>/dev/null || true)
local vite_procs=$(pgrep -f "vite.*--port 5173" 2>/dev/null || true)

if [[ -n "$fastapi_procs" ]]; then
    echo "   ⚠️  Warning: FastAPI processes still running: $fastapi_procs"
else
    echo "   ✅ No FastAPI processes running"
fi

if [[ -n "$vite_procs" ]]; then
    echo "   ⚠️  Warning: Vite processes still running: $vite_procs"
else
    echo "   ✅ No Vite processes running"
fi

echo ""
echo "✅ All services stopped successfully!"
echo ""
echo "💡 To start again: ./scripts/local-start.sh"
echo "📊 Check status:   docker compose ps"