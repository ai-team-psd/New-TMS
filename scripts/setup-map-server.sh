#!/bin/bash

# OpenStreetMap Tile Server Setup Script
# Based on https://github.com/Overv/openstreetmap-tile-server

set -e

echo "🗺️  OpenStreetMap Tile Server Setup"
echo "=================================="

# Check if Jordan OSM data exists
if [ ! -f "map/jordan-latest.osm.pbf" ]; then
    echo "❌ Error: jordan-latest.osm.pbf not found in map/ directory"
    echo "Please download Jordan OSM data first:"
    echo "wget -O map/jordan-latest.osm.pbf https://download.geofabrik.de/asia/jordan-latest.osm.pbf"
    exit 1
fi

echo "✅ Jordan OSM data found"

# Step 1: Build the map container
echo "🔨 Building map container..."
docker compose build map

# Step 2: Import OSM data
echo "📥 Importing OSM data (this may take a while)..."
echo "Starting database..."
docker compose up -d db

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
sleep 10

# Run the import
echo "🚀 Starting OSM data import..."
docker compose --profile map-import up map

echo "✅ OSM data import completed!"

# Step 3: Start the tile server
echo "🌐 Starting tile server..."
docker compose --profile map-server up -d map-server

echo "🎉 Setup complete!"
echo ""
echo "Your tile server is now running at:"
echo "  🌍 Tiles: http://localhost:88/tile/{z}/{x}/{y}.png"
echo "  🗺️  Demo: http://localhost:88/"
echo ""
echo "Example tile URL:"
echo "  http://localhost:88/tile/10/582/372.png"
echo ""
echo "To stop the server:"
echo "  docker compose --profile map-server down"
echo ""
echo "To view logs:"
echo "  docker compose logs map-server" 