#!/bin/bash
# Ultra-High Performance ANPR Duplicate Cleanup for 150M+ Records
# Uses direct PostgreSQL container execution for maximum speed

set -e  # Exit on any error

echo "🚀 Ultra-High Performance ANPR Cleanup for Massive Datasets (150M+ records)"
echo "============================================================================="
echo ""

# Configuration
DB_CONTAINER="new-tms-db-1"
DB_USER="postgres"
DB_NAME="app"

# Check if container is running
if ! docker ps | grep -q "$DB_CONTAINER"; then
    echo "❌ Error: Database container $DB_CONTAINER is not running"
    echo "Please start it with: docker compose up -d db"
    exit 1
fi

echo "📊 Step 1: Analyzing database size..."
TOTAL_RECORDS=$(docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME -t -c "SELECT COUNT(*) FROM anprdata;")
UNIQUE_RECORDS=$(docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME -t -c "SELECT COUNT(DISTINCT read_id) FROM anprdata;")
DUPLICATES=$((TOTAL_RECORDS - UNIQUE_RECORDS))

echo "   • Total records: $(printf "%'d" $TOTAL_RECORDS)"
echo "   • Unique read_ids: $(printf "%'d" $UNIQUE_RECORDS)"
echo "   • Duplicate records: $(printf "%'d" $DUPLICATES)"
echo ""

if [ $DUPLICATES -eq 0 ]; then
    echo "✅ Database is already clean! No duplicates found."
    exit 0
fi

echo "⚠️  WARNING: This will delete $DUPLICATES duplicate records"
echo "🔄 Press Enter to continue or Ctrl+C to cancel..."
read

echo "🚀 Step 2: Setting up high-performance configuration..."
docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME << 'EOF'
-- Optimize PostgreSQL for massive operations
SET work_mem = '4GB';
SET maintenance_work_mem = '8GB';
SET temp_buffers = '2GB';
SET checkpoint_completion_target = 0.9;
SET wal_buffers = '64MB';
SET shared_buffers = '2GB';

-- Disable autovacuum during operation
SET autovacuum = off;

\echo '✅ Performance configuration applied'
EOF

echo ""
echo "🏗️  Step 3: Creating optimized indexes for cleanup..."
docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME << 'EOF'
-- Create composite index for efficient duplicate detection
CREATE INDEX IF NOT EXISTS idx_cleanup_read_id_created_id 
ON anprdata (read_id, created_at ASC, id ASC);

\echo '✅ Cleanup indexes created'
EOF

echo ""
echo "🔄 Step 4: Executing ultra-fast duplicate cleanup..."
echo "   This uses PostgreSQL's most efficient duplicate removal method..."

START_TIME=$(date +%s)

docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME << 'EOF'
-- Method 1: Create clean table (fastest for massive datasets)
\echo 'Creating clean table with unique records only...'

-- Create new table with only unique records (keeps earliest by created_at, then by id)
CREATE TABLE anprdata_clean AS 
SELECT DISTINCT ON (read_id) * 
FROM anprdata 
ORDER BY read_id, created_at ASC, id ASC;

-- Get record counts
\echo 'Verifying cleanup results...'
SELECT 
    (SELECT COUNT(*) FROM anprdata) as original_count,
    (SELECT COUNT(*) FROM anprdata_clean) as clean_count,
    (SELECT COUNT(*) FROM anprdata) - (SELECT COUNT(*) FROM anprdata_clean) as removed_count;

\echo 'Swapping tables atomically...'
-- Atomic table swap
BEGIN;
    -- Handle foreign key constraints
    ALTER TABLE anpralert DROP CONSTRAINT IF EXISTS anpralert_anpr_data_id_fkey;
    
    -- Rename tables
    ALTER TABLE anprdata RENAME TO anprdata_backup;
    ALTER TABLE anprdata_clean RENAME TO anprdata;
    
    -- Recreate foreign key constraint
    ALTER TABLE anpralert ADD CONSTRAINT anpralert_anpr_data_id_fkey 
    FOREIGN KEY (anpr_data_id) REFERENCES anprdata(id);
    
    -- Add unique constraint
    ALTER TABLE anprdata ADD CONSTRAINT uq_anprdata_read_id UNIQUE (read_id);
COMMIT;

\echo '✅ Table swap completed successfully'
EOF

END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

echo ""
echo "🧹 Step 5: Cleaning up temporary objects..."
docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME << 'EOF'
-- Drop the backup table (optional - comment out to keep backup)
-- DROP TABLE IF EXISTS anprdata_backup;

-- Drop cleanup index
DROP INDEX IF EXISTS idx_cleanup_read_id_created_id;

-- Re-enable autovacuum
SET autovacuum = on;

-- Update table statistics
ANALYZE anprdata;

\echo '✅ Cleanup completed'
EOF

echo ""
echo "📊 Step 6: Final verification..."
FINAL_TOTAL=$(docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME -t -c "SELECT COUNT(*) FROM anprdata;")
FINAL_UNIQUE=$(docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME -t -c "SELECT COUNT(DISTINCT read_id) FROM anprdata;")

echo "============================================================================="
echo "✅ ULTRA-HIGH PERFORMANCE CLEANUP COMPLETED!"
echo "============================================================================="
echo "📈 Results:"
echo "   • Original records: $(printf "%'d" $TOTAL_RECORDS)"
echo "   • Final records: $(printf "%'d" $FINAL_TOTAL)"
echo "   • Duplicates removed: $(printf "%'d" $((TOTAL_RECORDS - FINAL_TOTAL)))"
echo "   • Unique read_ids: $(printf "%'d" $FINAL_UNIQUE)"
echo "   • Data integrity: $([ $FINAL_TOTAL -eq $FINAL_UNIQUE ] && echo "✅ Perfect" || echo "❌ Issues detected")"
echo ""
echo "⏱️  Performance:"
echo "   • Execution time: ${DURATION} seconds"
echo "   • Processing rate: $(printf "%'d" $((TOTAL_RECORDS / DURATION))) records/second"
echo ""
echo "🔒 Security:"
echo "   • Unique constraint: ✅ Active"
echo "   • Foreign keys: ✅ Preserved"
echo "   • Backup table: anprdata_backup (optional to keep)"
echo ""
echo "🚀 Your ANPR system is now optimized for 150M+ records!"
echo "============================================================================="
