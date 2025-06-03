#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== OpenStreetMap Tile Server - Complete Clean & Restart ===${NC}"
echo

# Function to run docker compose command (handles both v1 and v2)
run_docker_compose() {
    if command -v docker-compose &> /dev/null; then
        docker-compose "$@"
    else
        docker compose "$@"
    fi
}

# Step 1: Stop all map-related containers
echo -e "${YELLOW}Step 1: Stopping map containers...${NC}"
run_docker_compose down map map-import 2>/dev/null || true
run_docker_compose stop map map-import 2>/dev/null || true

# Step 2: Remove map containers (including stopped ones)
echo -e "${YELLOW}Step 2: Removing map containers...${NC}"
docker rm -f $(docker ps -a --filter="ancestor=new-tms-map" --format="{{.ID}}") 2>/dev/null || true
docker rm -f $(docker ps -a --filter="name=map" --format="{{.ID}}") 2>/dev/null || true
docker rm -f $(docker ps -a --filter="name=map-import" --format="{{.ID}}") 2>/dev/null || true

# Step 3: Remove map images
echo -e "${YELLOW}Step 3: Removing map images...${NC}"
docker rmi -f new-tms-map 2>/dev/null || true
docker rmi -f $(docker images --filter="reference=new-tms-map*" --format="{{.ID}}") 2>/dev/null || true
docker rmi -f overv/openstreetmap-tile-server 2>/dev/null || true

# Step 4: Remove map volumes
echo -e "${YELLOW}Step 4: Removing map volumes...${NC}"
run_docker_compose down -v --remove-orphans 2>/dev/null || true
docker volume rm new-tms_osm-data 2>/dev/null || true
docker volume rm new-tms_osm-tiles 2>/dev/null || true

# Step 5: Clean Docker system (optional - removes unused images/containers)
echo -e "${YELLOW}Step 5: Cleaning Docker system...${NC}"
docker system prune -f

# Step 6: Verify cleanup
echo -e "${YELLOW}Step 6: Verifying cleanup...${NC}"
echo "Remaining map containers:"
docker ps -a --filter="name=map" --format="table {{.Names}}\t{{.Status}}" || echo "None found"
echo
echo "Remaining map images:"
docker images --filter="reference=*map*" --format="table {{.Repository}}\t{{.Tag}}\t{{.Size}}" || echo "None found"
echo
echo "Remaining map volumes:"
docker volume ls --filter="name=osm" --format="table {{.Name}}\t{{.Driver}}" || echo "None found"
echo

# Step 7: Rebuild from scratch
echo -e "${GREEN}Step 7: Rebuilding map service from scratch...${NC}"
run_docker_compose build --no-cache map

# Step 8: Import Jordan OSM data
echo -e "${GREEN}Step 8: Importing Jordan OSM data...${NC}"
run_docker_compose --profile map-import up map-import

# Wait for import to complete
echo -e "${YELLOW}Waiting for import to complete...${NC}"
sleep 5

# Check if import was successful
if run_docker_compose logs map-import | grep -q "import complete"; then
    echo -e "${GREEN}✅ Import completed successfully!${NC}"
else
    echo -e "${RED}⚠️  Import may still be running. Check logs: docker compose logs map-import${NC}"
fi

# Step 9: Start the tile server
echo -e "${GREEN}Step 9: Starting tile server...${NC}"
run_docker_compose up -d map

# Step 10: Wait for server to start and test
echo -e "${YELLOW}Step 10: Testing tile server...${NC}"
sleep 10

# Test server response
if curl -f http://localhost:88/ &>/dev/null; then
    echo -e "${GREEN}✅ Tile server is running at http://localhost:88/${NC}"
else
    echo -e "${RED}⚠️  Tile server may still be starting. Check logs: docker compose logs map${NC}"
fi

echo
echo -e "${BLUE}=== Clean & Restart Complete ===${NC}"
echo -e "${GREEN}Map tile server has been completely rebuilt and restarted!${NC}"
echo
echo -e "${YELLOW}Available commands:${NC}"
echo "• View logs: docker compose logs map"
echo "• Check status: docker compose ps"
echo "• Access server: http://localhost:88/"
echo "• Test tile: http://localhost:88/tile/0/0/0.png"
echo
echo -e "${YELLOW}If you encounter issues:${NC}"
echo "• Check logs: docker compose logs map"
echo "• Restart server: docker compose restart map"
echo "• Re-import data: docker compose --profile map-import up map-import" 