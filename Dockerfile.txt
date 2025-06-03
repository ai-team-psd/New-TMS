FROM overv/openstreetmap-tile-server:latest

ENV UPDATES=disabled
ENV THREADS=4

COPY jordan-latest.osm.pbf /data/region.osm.pbf

# Prepare directories (still needed)
RUN mkdir -p /data/database /data/tiles /data/style && chown -R renderer: /data

# Default command (can be overridden)
CMD ["run"]
