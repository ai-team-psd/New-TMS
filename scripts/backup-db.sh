#!/bin/bash
#
# PostgreSQL Docker Backup Script
# Created: 2025-08-03
# Description: Creates a backup of PostgreSQL database in Docker container and copies to host
#

# Configuration variables
CONTAINER_NAME="new-tms-db-1"
DB_NAME="app"
DB_USER="postgres"
BACKUP_DIR="/tmp/backup"
HOST_BACKUP_DIR="/home/admins/backups"
PARALLEL_JOBS=8
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
LOG_FILE="${HOST_BACKUP_DIR}/backup_${TIMESTAMP}.log"

# Create host backup directory if it doesn't exist
mkdir -p "${HOST_BACKUP_DIR}"

# Start logging
exec > >(tee -a "${LOG_FILE}") 2>&1

echo "=== PostgreSQL Docker Backup Script ==="
echo "Starting backup at: $(date)"
echo "Container: ${CONTAINER_NAME}"
echo "Database: ${DB_NAME}"
echo "Using ${PARALLEL_JOBS} parallel jobs"

# Function to handle errors
handle_error() {
    echo "ERROR: $1" >&2
    exit 1
}

# Check if container is running
echo "Checking if container is running..."
if ! docker ps | grep -q ${CONTAINER_NAME}; then
    handle_error "Container ${CONTAINER_NAME} is not running!"
fi

# Check available space in container
echo "Checking available space in container..."
AVAILABLE_SPACE=$(docker exec ${CONTAINER_NAME} df -h /tmp | tail -1 | awk '{print $4}')
echo "Available space in container: ${AVAILABLE_SPACE}"

# Get database size for reference
echo "Getting database size..."
DB_SIZE=$(docker exec ${CONTAINER_NAME} psql -U ${DB_USER} -t -c "SELECT pg_size_pretty(pg_database_size('${DB_NAME}'));")
echo "Database size: ${DB_SIZE}"

# Create backup
echo "Creating backup in container (this may take several hours for 150M rows)..."
echo "Start time: $(date)"
if ! docker exec -t ${CONTAINER_NAME} pg_dump -U ${DB_USER} -d ${DB_NAME} -F d -j ${PARALLEL_JOBS} -f ${BACKUP_DIR}; then
    handle_error "Backup creation failed!"
fi
echo "Backup completed at: $(date)"

# Check backup size
BACKUP_SIZE=$(docker exec ${CONTAINER_NAME} du -sh ${BACKUP_DIR} | cut -f1)
echo "Backup size: ${BACKUP_SIZE}"

# Copy backup to host
echo "Copying backup from container to host..."
HOST_BACKUP_PATH="${HOST_BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}"
mkdir -p "${HOST_BACKUP_PATH}"
if ! docker cp ${CONTAINER_NAME}:${BACKUP_DIR} ${HOST_BACKUP_PATH}; then
    handle_error "Failed to copy backup from container!"
fi
echo "Backup copied to: ${HOST_BACKUP_PATH}"

# Verify backup integrity
echo "Verifying backup integrity..."
if ! docker exec ${CONTAINER_NAME} pg_restore -l ${BACKUP_DIR} > /dev/null; then
    echo "WARNING: Backup verification failed. The backup may be corrupted."
else
    echo "Backup verification successful."
fi

# Clean up container
echo "Cleaning up temporary files in container..."
if ! docker exec ${CONTAINER_NAME} rm -rf ${BACKUP_DIR}; then
    echo "WARNING: Failed to clean up temporary files in container."
else
    echo "Temporary files cleaned up successfully."
fi

# Final check of host backup
HOST_BACKUP_SIZE=$(du -sh ${HOST_BACKUP_PATH} | cut -f1)
echo "Final backup size on host: ${HOST_BACKUP_SIZE}"
echo "Backup stored in: ${HOST_BACKUP_PATH}"
echo "Backup log: ${LOG_FILE}"
echo "Backup process completed successfully at: $(date)"
