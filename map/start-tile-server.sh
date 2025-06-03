#!/bin/bash
set -e

echo "Starting OpenStreetMap tile server initialization..."

# Function to initialize database
init_database() {
    echo "Initializing database..."
    
    # Wait for PostgreSQL to be ready
    until pg_isready -h localhost -p 5432 -U postgres; do
        echo "Waiting for PostgreSQL to be ready..."
        sleep 2
    done
    
    # Set password for authentication
    export PGPASSWORD="$POSTGRES_PASSWORD"
    
    # Create renderer user and database if they don't exist
    psql -h localhost -p 5432 -U postgres -tc "SELECT 1 FROM pg_user WHERE usename = 'renderer'" | grep -q 1 || \
        psql -h localhost -p 5432 -U postgres -c "CREATE USER renderer;"
    
    psql -h localhost -p 5432 -U postgres -tc "SELECT 1 FROM pg_database WHERE datname = 'gis'" | grep -q 1 || \
        psql -h localhost -p 5432 -U postgres -c "CREATE DATABASE gis OWNER renderer;"
    
    # Add PostGIS extensions
    psql -h localhost -p 5432 -U postgres -d gis -c "CREATE EXTENSION IF NOT EXISTS postgis;"
    psql -h localhost -p 5432 -U postgres -d gis -c "CREATE EXTENSION IF NOT EXISTS hstore;"
    psql -h localhost -p 5432 -U postgres -d gis -c "ALTER TABLE geometry_columns OWNER TO renderer;"
    psql -h localhost -p 5432 -U postgres -d gis -c "ALTER TABLE spatial_ref_sys OWNER TO renderer;"
    
    echo "Database initialization completed."
}

# Import OSM data function
import_osm_data() {
    echo "Starting OSM data import..."
    
    # Initialize database
    init_database
    
    # Extract cache size from OSM2PGSQL_EXTRA_ARGS
    CACHE_SIZE=$(echo "$OSM2PGSQL_EXTRA_ARGS" | grep -o '\-C [0-9]*' | grep -o '[0-9]*' || echo "4096")
    
    # Set password for osm2pgsql
    export PGPASSWORD="$POSTGRES_PASSWORD"
    
    # Import OSM data
    echo "Importing OSM data with cache size: ${CACHE_SIZE}MB and ${THREADS} processes..."
    osm2pgsql \
        -C "$CACHE_SIZE" \
        --number-processes "$THREADS" \
        --slim \
        --drop \
        --hstore \
        --multi-geometry \
        --database gis \
        --username renderer \
        --host localhost \
        --port 5432 \
        --style /home/renderer/src/openstreetmap-carto-backup/openstreetmap-carto.style \
        /data/region.osm.pbf
    
    echo "OSM data import completed."
}

# Setup directories and permissions
setup_directories() {
    echo "Setting up directories and permissions..."
    
    # Create necessary directories
    mkdir -p /var/cache/renderd/tiles
    mkdir -p /run/renderd
    
    # Set ownership
    chown -R renderer:renderer /var/cache/renderd/
    chown -R renderer:renderer /run/renderd/
    
    echo "Directory setup completed."
}

# Start services function
start_services() {
    echo "Starting tile server services..."
    
    # Setup directories
    setup_directories
    
    # Start renderd as renderer user in background
    echo "Starting renderd..."
    sudo -u renderer renderd -f -c /etc/renderd.conf &
    
    # Wait a moment for renderd to start
    sleep 3
    
    # Start Apache in foreground
    echo "Starting Apache..."
    exec apache2ctl -D FOREGROUND
}

# Main execution
case "$1" in
    import)
        echo "Running in import mode..."
        import_osm_data
        echo "Import completed. Container will exit."
        ;;
    run)
        echo "Running in server mode..."
        start_services
        ;;
    *)
        echo "Usage: $0 {import|run}"
        echo "  import: Import OSM data into database"
        echo "  run: Start tile server services"
        exit 1
        ;;
esac 