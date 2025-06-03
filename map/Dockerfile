FROM overv/openstreetmap-tile-server

# Copy Jordan OSM data file to the expected location
COPY jordan-latest.osm.pbf /data/region.osm.pbf

# Create a custom script to handle regional imports properly
COPY regional-setup.sh /usr/local/bin/regional-setup.sh
RUN chmod +x /usr/local/bin/regional-setup.sh

# Override the entrypoint to use our regional setup
ENTRYPOINT ["/usr/local/bin/regional-setup.sh"] 