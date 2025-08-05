-- ANPR Cleanup with Progress Monitoring
-- Run this in interactive mode to see detailed progress

\echo '🚀 Starting ANPR Duplicate Cleanup with Progress Monitoring...'
\timing on

-- Step 1: Show current state
\echo '📊 Initial database state:'
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as duplicates_to_remove,
    pg_size_pretty(pg_total_relation_size('anprdata')) as table_size
FROM anprdata;

-- Step 2: Configure PostgreSQL
\echo '⚙️  Configuring PostgreSQL for optimal performance...'
SET work_mem = '2GB';
SET maintenance_work_mem = '4GB';
SET temp_buffers = '1GB';
SET synchronous_commit = off;
SET statement_timeout = '120min';

\echo '✅ Configuration complete. Starting cleanup process...'

-- Step 3: Create temporary table with progress
\echo '🔍 Creating list of records to keep...'
\echo 'Progress: Creating temporary table (this will take 5-10 minutes for 165M records)'
CREATE TEMPORARY TABLE temp_keep_ids AS
SELECT DISTINCT ON (read_id) id as keep_id, read_id
FROM anprdata
ORDER BY read_id, created_at ASC;

\echo '✅ Temporary table created successfully!'

-- Add index with progress
\echo '🔧 Adding index on temporary table...'
CREATE INDEX ON temp_keep_ids (keep_id);

\echo '📊 Records analysis:'
SELECT 
    COUNT(*) as records_to_keep,
    pg_size_pretty(pg_total_relation_size('temp_keep_ids')) as temp_table_size
FROM temp_keep_ids;

-- Show sample of what will be kept
\echo '📋 Sample of records that will be kept (oldest per read_id):'
SELECT read_id, keep_id FROM temp_keep_ids ORDER BY read_id LIMIT 5;

\echo '⚠️  About to start deletion process. This will take 10-30 minutes...'
\echo 'Progress: You can monitor from another terminal with:'
\echo '  docker exec -it new-tms-db-1 psql -U postgres -d app'
\echo '  Then run: SELECT COUNT(*) FROM anprdata;'

-- Step 4: Perform the cleanup with progress indication
\echo '🧹 Starting duplicate record removal...'
DELETE FROM anprdata 
WHERE id NOT IN (SELECT keep_id FROM temp_keep_ids);

\echo '✅ Deletion completed! Cleaning up...'

-- Step 5: Clean up temporary table
DROP TABLE temp_keep_ids;

-- Step 6: Add unique constraint
\echo '🔒 Adding unique constraint to prevent future duplicates...'
ALTER TABLE anprdata ADD CONSTRAINT uq_anprdata_read_id UNIQUE (read_id);

-- Step 7: Update statistics
\echo '📊 Updating table statistics...'
SET synchronous_commit = on;
ANALYZE anprdata;
VACUUM ANALYZE anprdata;

-- Step 8: Final results
\echo '🎉 Cleanup completed! Final results:'
SELECT 
    COUNT(*) as final_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as remaining_duplicates,
    pg_size_pretty(pg_total_relation_size('anprdata')) as final_table_size
FROM anprdata;

-- Verify data integrity
DO $$
DECLARE
    total_count bigint;
    unique_count bigint;
BEGIN
    SELECT COUNT(*), COUNT(DISTINCT read_id) INTO total_count, unique_count FROM anprdata;
    
    IF total_count = unique_count THEN
        RAISE NOTICE '✅ SUCCESS: All duplicates removed successfully!';
        RAISE NOTICE 'Final count: % records, all unique', total_count;
    ELSE
        RAISE NOTICE '⚠️  WARNING: % duplicates still remain!', total_count - unique_count;
    END IF;
END $$;

\timing off
\echo '🏁 ANPR duplicate cleanup process completed!'
