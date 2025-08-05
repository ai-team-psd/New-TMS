-- Optimized ANPR Cleanup - Avoids expensive GROUP BY operations
-- Uses indexed sequential processing instead of duplicate detection

\echo '🚀 Optimized ANPR Cleanup - Sequential Processing...'
\timing on

-- Step 1: Show current state
\echo '📊 Current database state:'
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as duplicates_to_remove,
    pg_size_pretty(pg_total_relation_size('anprdata')) as table_size
FROM anprdata;

-- Step 2: Configure for optimized processing
\echo '⚙️ Configuring for optimized processing...'
SET work_mem = '2GB';
SET maintenance_work_mem = '4GB';
SET temp_buffers = '1GB';
SET synchronous_commit = off;
SET statement_timeout = '2hour';  -- Longer timeout for large operations
SET lock_timeout = '30min';

-- Step 3: Create optimized cleanup function using cursor-based approach
\echo '🔧 Creating optimized cleanup function...'
CREATE OR REPLACE FUNCTION cleanup_anpr_optimized()
RETURNS TABLE(
    batch_num INT,
    processed_read_ids BIGINT,
    deleted_count BIGINT,
    remaining_total BIGINT,
    batch_time_seconds NUMERIC
) AS $$
DECLARE
    current_batch INT := 1;
    total_deleted BIGINT := 0;
    batch_deleted BIGINT;
    remaining_records BIGINT;
    batch_start_time TIMESTAMP;
    batch_end_time TIMESTAMP;
    batch_duration NUMERIC;
    batch_size BIGINT := 50000; -- Process 50K read_ids per batch
    min_read_id BIGINT;
    max_read_id BIGINT;
    current_min_read_id BIGINT;
    current_max_read_id BIGINT;
    read_ids_processed BIGINT := 0;
BEGIN
    RAISE NOTICE 'Starting optimized sequential cleanup...';
    
    -- Get read_id range for processing
    SELECT MIN(read_id), MAX(read_id) INTO min_read_id, max_read_id FROM anprdata;
    RAISE NOTICE 'Processing read_id range: % to %', min_read_id, max_read_id;
    
    current_min_read_id := min_read_id;
    
    -- Main processing loop - process by read_id ranges instead of GROUP BY
    LOOP
        batch_start_time := clock_timestamp();
        current_max_read_id := current_min_read_id + batch_size - 1;
        
        -- Exit if we've processed all read_ids
        EXIT WHEN current_min_read_id > max_read_id;
        
        -- Clean duplicates in this read_id range using window function
        WITH duplicates_to_delete AS (
            SELECT id
            FROM (
                SELECT id, read_id,
                       ROW_NUMBER() OVER (PARTITION BY read_id ORDER BY created_at ASC) as rn
                FROM anprdata 
                WHERE read_id >= current_min_read_id 
                  AND read_id <= current_max_read_id
            ) ranked
            WHERE rn > 1  -- Keep only the first record per read_id
        )
        DELETE FROM anprdata 
        WHERE id IN (SELECT id FROM duplicates_to_delete);
        
        GET DIAGNOSTICS batch_deleted = ROW_COUNT;
        total_deleted := total_deleted + batch_deleted;
        read_ids_processed := read_ids_processed + batch_size;
        
        -- Get current total count
        SELECT COUNT(*) INTO remaining_records FROM anprdata;
        
        batch_end_time := clock_timestamp();
        batch_duration := EXTRACT(EPOCH FROM (batch_end_time - batch_start_time));
        
        RAISE NOTICE 'Batch %: read_ids %-% processed, % deleted (% total), % records remaining, %.2f seconds',
            current_batch, current_min_read_id, current_max_read_id, 
            batch_deleted, total_deleted, remaining_records, batch_duration;
        
        -- Return progress
        batch_num := current_batch;
        processed_read_ids := read_ids_processed;
        deleted_count := batch_deleted;
        remaining_total := remaining_records;
        batch_time_seconds := batch_duration;
        RETURN NEXT;
        
        current_batch := current_batch + 1;
        current_min_read_id := current_max_read_id + 1;
        
        -- Safety exit after 5000 batches
        EXIT WHEN current_batch > 5000;
        
        -- Brief pause every 20 batches
        IF current_batch % 20 = 0 THEN
            PERFORM pg_sleep(5);
            -- Update statistics periodically
            ANALYZE anprdata;
        END IF;
        
    END LOOP;
    
    RAISE NOTICE 'Optimized cleanup completed! Total deleted: %', total_deleted;
    
END;
$$ LANGUAGE plpgsql;

-- Step 4: Execute optimized cleanup
\echo '🧹 Starting optimized sequential cleanup...'
\echo 'Processing 50,000 read_ids per batch by range...'
\echo 'This avoids expensive GROUP BY operations...'

SELECT * FROM cleanup_anpr_optimized();

-- Step 5: Verify final cleanup
\echo '📊 Verifying final cleanup results...'
SELECT 
    COUNT(*) as final_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as remaining_duplicates,
    pg_size_pretty(pg_total_relation_size('anprdata')) as table_size
FROM anprdata;

-- Step 6: Only add constraint if no duplicates remain
\echo '🔍 Checking if unique constraint can be added...'
DO $$
DECLARE
    duplicate_count BIGINT;
BEGIN
    SELECT COUNT(*) - COUNT(DISTINCT read_id) INTO duplicate_count FROM anprdata;
    
    IF duplicate_count = 0 THEN
        RAISE NOTICE 'Adding unique constraint - no duplicates detected!';
        ALTER TABLE anprdata ADD CONSTRAINT uq_anprdata_read_id UNIQUE (read_id);
        RAISE NOTICE '✅ Unique constraint added successfully!';
    ELSE
        RAISE NOTICE '⚠️  Cannot add unique constraint - % duplicates still remain', duplicate_count;
        RAISE NOTICE 'Consider running the cleanup again or investigating the remaining duplicates';
    END IF;
END $$;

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
        ELSE '⚠️  ' || (COUNT(*) - COUNT(DISTINCT read_id))::text || ' duplicates remain'
    END as integrity_check
FROM anprdata;

-- Cleanup function
DROP FUNCTION IF EXISTS cleanup_anpr_optimized();

\echo '🎉 Optimized ANPR cleanup completed!'
\timing off
