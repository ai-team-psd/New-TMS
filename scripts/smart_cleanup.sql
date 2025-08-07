-- Smart ANPR Cleanup - Processes Only Existing Read IDs
-- Uses actual data distribution instead of empty ranges

\echo '🎯 Smart ANPR Cleanup - Data-Driven Processing...'
\timing on

-- Step 1: Show current state
\echo '📊 Current database state:'
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as duplicates_to_remove
FROM anprdata;

-- Step 2: Configure for smart processing
\echo '⚙️ Configuring for smart processing...'
SET work_mem = '12GB';
SET maintenance_work_mem = '10GB';
SET synchronous_commit = off;
SET statement_timeout = '180min';
SET lock_timeout = '30min';

-- Step 3: Create smart cleanup using actual duplicate read_ids
\echo '🧠 Creating smart cleanup function...'
CREATE OR REPLACE FUNCTION cleanup_anpr_smart()
RETURNS TABLE(
    batch_num INT,
    deleted_count BIGINT,
    total_deleted BIGINT,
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
    batch_size INT := 5000; -- Process 5K duplicate read_ids per batch
    duplicate_read_ids_remaining BIGINT;
BEGIN
    RAISE NOTICE 'Starting smart cleanup using actual duplicate read_ids...';
    
    -- Main processing loop
    LOOP
        batch_start_time := clock_timestamp();
        
        -- Check if any duplicates remain
        SELECT COUNT(*) INTO duplicate_read_ids_remaining
        FROM (
            SELECT read_id 
            FROM anprdata 
            GROUP BY read_id 
            HAVING COUNT(*) > 1
            LIMIT 1
        ) check_dupes;
        
        -- Exit if no more duplicates
        EXIT WHEN duplicate_read_ids_remaining = 0;
        
        -- Process batch using direct duplicate removal
        WITH duplicate_records AS (
            SELECT id, read_id,
                   ROW_NUMBER() OVER (PARTITION BY read_id ORDER BY created_at ASC) as rn
            FROM anprdata a
            WHERE read_id IN (
                -- Get actual duplicate read_ids for this batch
                SELECT read_id 
                FROM anprdata 
                GROUP BY read_id 
                HAVING COUNT(*) > 1
                LIMIT batch_size
            )
        ),
        records_to_delete AS (
            SELECT id FROM duplicate_records WHERE rn > 1
        )
        DELETE FROM anprdata 
        WHERE id IN (SELECT id FROM records_to_delete);
        
        GET DIAGNOSTICS batch_deleted = ROW_COUNT;
        total_deleted := total_deleted + batch_deleted;
        
        -- Calculate remaining duplicates
        SELECT COUNT(*) - COUNT(DISTINCT read_id) INTO remaining_dupes FROM anprdata;
        
        batch_end_time := clock_timestamp();
        batch_duration := EXTRACT(EPOCH FROM (batch_end_time - batch_start_time));
        
        RAISE NOTICE 'Batch %: % deleted (% total), % duplicates remaining, %.2f seconds',
            current_batch, batch_deleted, total_deleted, remaining_dupes, batch_duration;
        
        -- Return progress
        batch_num := current_batch;
        deleted_count := batch_deleted;
        total_deleted := total_deleted;
        remaining_duplicates := remaining_dupes;
        batch_time_seconds := batch_duration;
        RETURN NEXT;
        
        current_batch := current_batch + 1;
        
        -- Safety exit after 10000 batches
        EXIT WHEN current_batch > 10000;
        
        -- Pause and analyze every 50 batches
        IF current_batch % 50 = 0 THEN
            RAISE NOTICE 'Pausing for statistics update...';
            ANALYZE anprdata;
            PERFORM pg_sleep(10);
        END IF;
        
    END LOOP;
    
    RAISE NOTICE 'Smart cleanup completed! Total deleted: %', total_deleted;
    
END;
$$ LANGUAGE plpgsql;

-- Step 4: Execute smart cleanup
\echo '🧹 Starting smart cleanup...'
\echo 'Processing 5,000 actual duplicate read_ids per batch...'
\echo 'Only processes read_ids that have duplicates...'

SELECT * FROM cleanup_anpr_smart();

-- Step 5: Verify final cleanup
\echo '📊 Final verification:'
SELECT 
    COUNT(*) as final_records,
    COUNT(DISTINCT read_id) as unique_read_ids,
    COUNT(*) - COUNT(DISTINCT read_id) as remaining_duplicates,
    pg_size_pretty(pg_total_relation_size('anprdata')) as table_size
FROM anprdata;

-- Step 6: Add unique constraint if successful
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
    END IF;
END $$;

-- Step 7: Final optimization
\echo '⚙️ Final optimization...'
SET synchronous_commit = on;
ANALYZE anprdata;
VACUUM anprdata;

-- Step 8: Final summary
\echo '✅ Smart cleanup summary:'
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT read_id) as unique_records,
    pg_size_pretty(pg_total_relation_size('anprdata')) as table_size,
    CASE 
        WHEN COUNT(*) = COUNT(DISTINCT read_id) THEN '✅ SUCCESS: No duplicates!'
        ELSE '⚠️  ' || (COUNT(*) - COUNT(DISTINCT read_id))::text || ' duplicates remain'
    END as status
FROM anprdata;

-- Cleanup
DROP FUNCTION IF EXISTS cleanup_anpr_smart();

\echo '🎉 Smart ANPR cleanup completed!'
\timing off
