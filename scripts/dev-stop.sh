#!/bin/bash

# New-TMS Local Development Stop Script
# This script stops the infrastructure services

set -e

echo "🛑 Stopping New-TMS Development Environment"
echo "============================================"

# Check what's currently running
echo "📊 Current service status:"
docker compose ps

echo ""
echo "🔄 Stopping infrastructure services..."

# Stop services gracefully
docker compose down

echo ""
echo "✅ All services stopped successfully!"
echo ""
echo "💡 Quick restart: ./scripts/dev-start.sh"
echo "📊 Check status:  docker compose ps"