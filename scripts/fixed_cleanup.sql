-- Test ANPR Duplicate Cleanup - Delete 100 Duplicates Only
-- Test batch to verify logic works before processing all 22M duplicates
-- 
-- Usage: 
-- docker exec -i new-tms-db-1 psql -U postgres -d app < scripts/fixed_cleanup.sql

\echo '🧪 Testing ANPR Duplicate Cleanup - 100 Records Only...'
\timing on

-- Step 1: Show current state
\echo '📊 Current database state:'
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as duplicates_to_remove
FROM anprdata;

-- Step 2: Configure PostgreSQL for test (lighter settings)
\echo '⚙️  Configuring PostgreSQL for test run...'
SET work_mem = '512MB';                  -- Reduced for test
SET maintenance_work_mem = '1GB';        -- Reduced for test
SET temp_buffers = '256MB';              -- Reduced for test
SET synchronous_commit = off;
SET statement_timeout = '10min';         -- Short timeout for test

-- Step 3: Create temporary table with IDs to keep (TEST - first 100 duplicate read_ids only)
\echo '🔍 Creating test list - first 100 read_ids with duplicates...'
CREATE TEMPORARY TABLE temp_test_readids AS
SELECT read_id, COUNT(*) as dup_count
FROM anprdata 
GROUP BY read_id 
HAVING COUNT(*) > 1
LIMIT 100;

\echo '📊 Test scope:'
SELECT 
    COUNT(*) as duplicate_readids_to_test,
    SUM(dup_count) as total_records_for_test_readids,
    SUM(dup_count) - COUNT(*) as duplicates_to_delete_in_test
FROM temp_test_readids;

-- Create temp table with IDs to keep (oldest record for each test read_id)
\echo '🔍 Creating list of records to keep for test...'
CREATE TEMPORARY TABLE temp_keep_ids AS
SELECT DISTINCT ON (a.read_id) a.id as keep_id, a.read_id
FROM anprdata a
INNER JOIN temp_test_readids t ON a.read_id = t.read_id
ORDER BY a.read_id, a.created_at ASC;

-- Add index for performance
\echo '🔧 Adding index on temporary table...'
CREATE INDEX ON temp_keep_ids (keep_id);

\echo '📊 Records that will be kept:'
SELECT COUNT(*) as records_to_keep FROM temp_keep_ids;

-- Step 4: Perform the TEST cleanup (delete duplicates for test read_ids only)
\echo '🧹 TEST: Removing duplicate records for 100 read_ids only (should be fast)...'
DELETE FROM anprdata 
WHERE read_id IN (SELECT read_id FROM temp_test_readids)
  AND id NOT IN (SELECT keep_id FROM temp_keep_ids);

-- Step 5: Clean up temporary tables
\echo '🧹 Cleaning up temporary tables...'
DROP TABLE temp_keep_ids;
DROP TABLE temp_test_readids;

-- Step 6: Do NOT add unique constraint yet (still have duplicates)
\echo '⚠️  Skipping unique constraint - this was just a test of 100 read_ids...'

-- Step 7: Re-enable optimizations and update statistics
\echo '⚙️  Re-enabling database optimizations...'
SET synchronous_commit = on;

-- Update table statistics
\echo '📊 Updating table statistics...'
ANALYZE anprdata;
VACUUM ANALYZE anprdata;

-- Step 8: Show test results
\echo '✅ TEST completed! Results:'
SELECT 
    COUNT(*) as final_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as remaining_duplicates,
    pg_size_pretty(pg_total_relation_size('anprdata')) as table_size
FROM anprdata;

-- Verify test worked
\echo '🔍 Verifying test results:'
DO $$
DECLARE
    total_count bigint;
    unique_count bigint;
    duplicates_remaining bigint;
BEGIN
    SELECT COUNT(*), COUNT(DISTINCT read_id) INTO total_count, unique_count FROM anprdata;
    duplicates_remaining := total_count - unique_count;
    
    RAISE NOTICE 'TEST RESULTS:';
    RAISE NOTICE 'Total records: %', total_count;
    RAISE NOTICE 'Unique read_ids: %', unique_count;
    RAISE NOTICE 'Remaining duplicates: %', duplicates_remaining;
    
    IF duplicates_remaining < 22867729 THEN
        RAISE NOTICE '✅ TEST SUCCESS: Some duplicates were removed!';
        RAISE NOTICE 'Ready to process remaining % duplicates', duplicates_remaining;
    ELSE
        RAISE NOTICE '❌ TEST FAILED: No duplicates were removed';
    END IF;
END $$;

\echo '🧪 Test of 100 read_ids completed!'
\timing off
