#!/bin/bash
set -e

echo "🗺️  Regional OpenStreetMap Tile Server Setup"
echo "============================================="

# Function to create missing tables for regional imports
create_missing_tables() {
    echo "Creating missing tables for regional import..."
    
    export PGPASSWORD="renderer"
    
    # Create missing tables that openstreetmap-carto expects
    psql -h localhost -U renderer -d gis << 'EOF'
-- Drop and recreate tables to ensure correct schema
DROP TABLE IF EXISTS icesheet_polygons CASCADE;
DROP TABLE IF EXISTS icesheet_outlines CASCADE;
DROP TABLE IF EXISTS simplified_water_polygons CASCADE;
DROP TABLE IF EXISTS water_polygons CASCADE;

-- Create icesheet_polygons table (empty for regional imports)
CREATE TABLE icesheet_polygons (
    way geometry(Geometry,3857)
);

-- Create icesheet_outlines table (empty for regional imports)  
CREATE TABLE icesheet_outlines (
    way geometry(Geometry,3857),
    ice_edge text
);

-- Create simplified_water_polygons table (empty for regional imports)
CREATE TABLE simplified_water_polygons (
    way geometry(Geometry,3857)
);

-- Create water_polygons table (empty for regional imports)
CREATE TABLE water_polygons (
    way geometry(Geometry,3857)
);

-- Create missing Natural Earth tables that mapnik.xml expects
CREATE TABLE IF NOT EXISTS ne_110m_admin_0_boundary_lines_land (way geometry(Geometry,3857));
CREATE TABLE IF NOT EXISTS ne_50m_admin_0_boundary_lines_land (way geometry(Geometry,3857));
CREATE TABLE IF NOT EXISTS ne_10m_admin_0_boundary_lines_land (way geometry(Geometry,3857));
CREATE TABLE IF NOT EXISTS ne_110m_populated_places (way geometry(Geometry,3857), name text);
CREATE TABLE IF NOT EXISTS ne_50m_populated_places (way geometry(Geometry,3857), name text);
CREATE TABLE IF NOT EXISTS ne_10m_populated_places (way geometry(Geometry,3857), name text);

-- Grant permissions
GRANT SELECT ON ALL TABLES IN SCHEMA public TO renderer;

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS icesheet_polygons_way_idx ON icesheet_polygons USING gist (way);
CREATE INDEX IF NOT EXISTS icesheet_outlines_way_idx ON icesheet_outlines USING gist (way);
CREATE INDEX IF NOT EXISTS simplified_water_polygons_way_idx ON simplified_water_polygons USING gist (way);
CREATE INDEX IF NOT EXISTS water_polygons_way_idx ON water_polygons USING gist (way);

EOF
    
    echo "✅ Missing tables created successfully"
}

# Function to import OSM data
import_osm_data() {
    echo "🚀 Starting OSM data import..."
    
    # Start PostgreSQL
    service postgresql start
    
    # Wait for PostgreSQL to be ready
    until pg_isready -h localhost -p 5432 -U postgres; do
        echo "⏳ Waiting for PostgreSQL..."
        sleep 2
    done
    
    # Create user and database if they don't exist
    export PGPASSWORD="$POSTGRES_PASSWORD"
    
    sudo -u postgres psql -tc "SELECT 1 FROM pg_user WHERE usename = 'renderer'" | grep -q 1 || \
        sudo -u postgres psql -c "CREATE USER renderer PASSWORD 'renderer';"
    
    sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname = 'gis'" | grep -q 1 || \
        sudo -u postgres psql -c "CREATE DATABASE gis OWNER renderer;"
    
    # Add PostGIS extensions
    sudo -u postgres psql -d gis -c "CREATE EXTENSION IF NOT EXISTS postgis;"
    sudo -u postgres psql -d gis -c "CREATE EXTENSION IF NOT EXISTS hstore;"
    sudo -u postgres psql -d gis -c "ALTER TABLE geometry_columns OWNER TO renderer;"
    sudo -u postgres psql -d gis -c "ALTER TABLE spatial_ref_sys OWNER TO renderer;"
    
    # Import OSM data with osm2pgsql
    export PGPASSWORD="renderer"
    
    osm2pgsql \
        --create \
        --slim \
        --drop \
        --cache ${OSM2PGSQL_CACHE:-4096} \
        --number-processes ${THREADS:-4} \
        --hstore \
        --multi-geometry \
        --database gis \
        --username renderer \
        --host localhost \
        --port 5432 \
        --style /home/renderer/src/openstreetmap-carto-backup/openstreetmap-carto.style \
        /data/region.osm.pbf
    
    # Create missing tables for regional import
    create_missing_tables
    
    echo "✅ OSM data import completed"
}

# Function to configure database authentication
configure_database_auth() {
    echo "Configuring PostgreSQL authentication..."
    
    # Configure pg_hba.conf for md5 authentication
    sed -i "s/local   all             all                                     peer/local   all             all                                     md5/" /etc/postgresql/15/main/pg_hba.conf
    echo "local all renderer md5" >> /etc/postgresql/15/main/pg_hba.conf
    echo "host all renderer 127.0.0.1/32 md5" >> /etc/postgresql/15/main/pg_hba.conf
    
    # Restart PostgreSQL to apply changes
    service postgresql restart
    
    # Wait for PostgreSQL to be ready again
    until pg_isready -h localhost -p 5432 -U postgres; do
        echo "⏳ Waiting for PostgreSQL restart..."
        sleep 2
    done
    
    echo "✅ Database authentication configured"
}

# Function to fix mapnik.xml database connections
fix_mapnik_xml() {
    echo "Fixing mapnik.xml database connections..."
    
    # Add database credentials to mapnik.xml
    sed -i 's|<Parameter name="dbname"><!\[CDATA\[gis\]\]></Parameter>|<Parameter name="dbname"><![CDATA[gis]]></Parameter>\n      <Parameter name="user"><![CDATA[renderer]]></Parameter>\n      <Parameter name="password"><![CDATA[renderer]]></Parameter>|g' /home/renderer/src/openstreetmap-carto/mapnik.xml
    
    echo "✅ Mapnik XML fixed"
}

# Function to start the tile server
start_server() {
    echo "🌐 Starting tile server..."
    
    # Start PostgreSQL
    service postgresql start
    
    # Wait for PostgreSQL
    until pg_isready -h localhost -p 5432 -U postgres; do
        echo "⏳ Waiting for PostgreSQL..."
        sleep 2
    done
    
    # Configure database authentication
    configure_database_auth
    
    # Ensure missing tables exist
    create_missing_tables
    
    # Fix mapnik.xml database connections
    fix_mapnik_xml
    
    # Generate mapnik.xml if it doesn't exist
    if [ ! -f /data/style/mapnik.xml ]; then
        echo "Generating mapnik.xml style..."
        # Copy style files if not present
        if [ ! "$(ls -A /data/style/)" ]; then
            cp -r /home/renderer/src/openstreetmap-carto-backup/* /data/style/
        fi
        cd /data/style/
        carto project.mml > mapnik.xml
        echo "✅ Style generated successfully"
    fi
    
    # Update renderd configuration to point to the correct mapnik.xml
    sed -i 's|XML=/home/renderer/src/openstreetmap-carto/mapnik.xml|XML=/data/style/mapnik.xml|g' /etc/renderd.conf
    
    # Start renderd
    echo "Starting renderd..."
    sudo -u renderer renderd -f -c /etc/renderd.conf &
    
    # Wait for renderd to start
    sleep 5
    
    # Start Apache
    echo "Starting Apache..."
    exec apache2ctl -D FOREGROUND
}

# Main execution
case "$1" in
    import)
        echo "🔄 Running import mode..."
        import_osm_data
        ;;
    run)
        echo "🚀 Running server mode..."
        start_server
        ;;
    *)
        echo "Usage: $0 {import|run}"
        echo "  import: Import OSM data into database"
        echo "  run: Start tile server"
        exit 1
        ;;
esac 