-- Direct ANPR Duplicate Cleanup SQL Script
-- Run this directly in PostgreSQL to clean duplicates efficiently
-- 
-- Usage: 
-- docker exec -i new-tms-db-1 psql -U postgres -d app < scripts/direct_cleanup.sql
--
-- Or run interactively:
-- docker exec -it new-tms-db-1 psql -U postgres -d app
-- Then copy and paste this SQL

\echo '🚀 Starting Direct ANPR Duplicate Cleanup...'
\timing on

-- Step 1: Show current state
\echo '📊 Current database state:'
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as duplicates_to_remove
FROM anprdata;

-- Step 2: Configure PostgreSQL for optimal performance
\echo '⚙️  Configuring PostgreSQL for optimal cleanup performance...'
SET work_mem = '2GB';
SET maintenance_work_mem = '4GB';
SET temp_buffers = '1GB';
SET synchronous_commit = off;
-- Note: autovacuum cannot be changed in session, skip it
SET statement_timeout = '120min';

-- Step 3: Create temporary table with IDs to keep (oldest record for each read_id based on created_at)
\echo '🔍 Creating list of records to keep (this may take 5-10 minutes)...'
CREATE TEMPORARY TABLE temp_keep_ids AS
SELECT DISTINCT ON (read_id) id as keep_id, read_id
FROM anprdata
ORDER BY read_id, created_at ASC;

-- Add index for performance
CREATE INDEX ON temp_keep_ids (keep_id);

\echo '📊 Records that will be kept:'
SELECT COUNT(*) as records_to_keep FROM temp_keep_ids;

-- Step 4: Perform the cleanup (delete duplicates)
\echo '🧹 Removing duplicate records (this may take 10-30 minutes)...'
DELETE FROM anprdata 
WHERE id NOT IN (SELECT keep_id FROM temp_keep_ids);

-- Step 5: Clean up temporary table
DROP TABLE temp_keep_ids;

-- Step 6: Add unique constraint to prevent future duplicates
\echo '🔒 Adding unique constraint to prevent future duplicates...'
ALTER TABLE anprdata ADD CONSTRAINT uq_anprdata_read_id UNIQUE (read_id);

-- Step 7: Re-enable optimizations and update statistics
\echo '⚙️  Re-enabling database optimizations...'
-- Note: autovacuum was not changed, only reset synchronous_commit
SET synchronous_commit = on;

-- Update table statistics
\echo '📊 Updating table statistics...'
ANALYZE anprdata;
VACUUM ANALYZE anprdata;

-- Step 8: Show final results
\echo '✅ Cleanup completed! Final database state:'
SELECT 
    COUNT(*) as final_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as remaining_duplicates,
    pg_size_pretty(pg_total_relation_size('anprdata')) as table_size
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

\echo '🎉 ANPR duplicate cleanup completed!'
\timing off
