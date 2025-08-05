-- Production ANPR Batch Cleanup - Process All Remaining Duplicates
-- Processes duplicates in 10K batches to avoid timeouts
-- Current state: 22,867,129 duplicates remaining

\echo '🚀 Production ANPR Batch Cleanup - Processing All Remaining Duplicates...'
\timing on

-- Step 1: Show current state
\echo '📊 Current database state:'
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as duplicates_to_remove
FROM anprdata;

-- Step 2: Configure for production batch processing
\echo '⚙️ Configuring for production batch processing...'
SET work_mem = '1GB';
SET maintenance_work_mem = '2GB';
SET temp_buffers = '512MB';
SET synchronous_commit = off;
SET statement_timeout = '30min';
SET lock_timeout = '10min';

-- Step 3: Create batch processing function
\echo '🔧 Creating production batch cleanup function...'
CREATE OR REPLACE FUNCTION cleanup_anpr_production()
RETURNS TABLE(
    batch_num INT,
    deleted_count BIGINT,
    remaining_duplicates BIGINT,
    batch_time_seconds NUMERIC
) AS $$
DECLARE
    current_batch INT := 1;
    total_deleted BIGINT := 0;
    batch_deleted BIGINT;
    remaining_dupes BIGINT;
    batch_start_time TIMESTAMP;
    batch_end_time TIMESTAMP;
    batch_duration NUMERIC;
    batch_size INT := 10000; -- Process 10K read_ids per batch
BEGIN
    RAISE NOTICE 'Starting production batch cleanup...';
    
    -- Main processing loop
    LOOP
        batch_start_time := clock_timestamp();
        
        -- Create temp table for this batch of duplicate read_ids
        DROP TABLE IF EXISTS temp_batch_readids;
        CREATE TEMPORARY TABLE temp_batch_readids AS
        SELECT read_id, COUNT(*) as dup_count
        FROM anprdata 
        GROUP BY read_id 
        HAVING COUNT(*) > 1
        LIMIT batch_size;
        
        -- Exit if no more duplicates
        EXIT WHEN (SELECT COUNT(*) FROM temp_batch_readids) = 0;
        
        CREATE INDEX ON temp_batch_readids(read_id);
        
        -- Create temp table with IDs to keep for this batch
        DROP TABLE IF EXISTS temp_batch_keep_ids;
        CREATE TEMPORARY TABLE temp_batch_keep_ids AS
        SELECT DISTINCT ON (a.read_id) a.id as keep_id, a.read_id
        FROM anprdata a
        INNER JOIN temp_batch_readids t ON a.read_id = t.read_id
        ORDER BY a.read_id, a.created_at ASC;
        
        CREATE INDEX ON temp_batch_keep_ids(keep_id);
        
        -- Delete duplicates for this batch
        DELETE FROM anprdata 
        WHERE read_id IN (SELECT read_id FROM temp_batch_readids)
          AND id NOT IN (SELECT keep_id FROM temp_batch_keep_ids);
        
        GET DIAGNOSTICS batch_deleted = ROW_COUNT;
        total_deleted := total_deleted + batch_deleted;
        
        -- Calculate remaining duplicates
        SELECT COUNT(*) - COUNT(DISTINCT read_id) INTO remaining_dupes FROM anprdata;
        
        batch_end_time := clock_timestamp();
        batch_duration := EXTRACT(EPOCH FROM (batch_end_time - batch_start_time));
        
        RAISE NOTICE 'Batch % completed: % deleted (% total), % duplicates remaining, %.2f seconds',
            current_batch, batch_deleted, total_deleted, remaining_dupes, batch_duration;
        
        -- Return progress
        batch_num := current_batch;
        deleted_count := batch_deleted;
        remaining_duplicates := remaining_dupes;
        batch_time_seconds := batch_duration;
        RETURN NEXT;
        
        current_batch := current_batch + 1;
        
        -- Clean up temp tables
        DROP TABLE temp_batch_readids;
        DROP TABLE temp_batch_keep_ids;
        
        -- Safety exit after 3000 batches (should be way more than enough)
        EXIT WHEN current_batch > 3000;
        
        -- Brief pause every 10 batches to allow other operations
        IF current_batch % 10 = 0 THEN
            PERFORM pg_sleep(2);
        END IF;
        
    END LOOP;
    
    RAISE NOTICE 'Production batch cleanup completed! Total deleted: %', total_deleted;
    
END;
$$ LANGUAGE plpgsql;

-- Step 4: Execute production batch cleanup
\echo '🧹 Starting production batch cleanup...'
\echo 'Processing 10,000 read_ids per batch...'
\echo 'Progress will be shown for each batch...'

SELECT * FROM cleanup_anpr_production();

-- Step 5: Verify final cleanup
\echo '📊 Verifying final cleanup results...'
SELECT 
    COUNT(*) as final_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as remaining_duplicates
FROM anprdata;

-- Step 6: Add unique constraint (should work now)
\echo '🔒 Adding unique constraint to prevent future duplicates...'
ALTER TABLE anprdata ADD CONSTRAINT uq_anprdata_read_id UNIQUE (read_id);

-- Step 7: Final optimization
\echo '⚙️ Final optimization and statistics update...'
SET synchronous_commit = on;
ANALYZE anprdata;
VACUUM anprdata;

-- Step 8: Final verification
\echo '✅ Final verification and summary:'
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT read_id) as unique_records,
    pg_size_pretty(pg_total_relation_size('anprdata')) as table_size,
    CASE 
        WHEN COUNT(*) = COUNT(DISTINCT read_id) THEN '✅ No duplicates'
        ELSE '❌ ' || (COUNT(*) - COUNT(DISTINCT read_id))::text || ' duplicates remain'
    END as integrity_check
FROM anprdata;

-- Cleanup function
DROP FUNCTION IF EXISTS cleanup_anpr_production();

\echo '🎉 Production ANPR cleanup completed successfully!'
\timing off
