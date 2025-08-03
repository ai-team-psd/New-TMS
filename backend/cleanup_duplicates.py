#!/usr/bin/env python3
"""
Script to clean up duplicate ANPR records based on read_id.
Keeps only the earliest record (by created_at) for each unique read_id.
"""

import time
from datetime import datetime
from sqlmodel import Session, select, text
from app.core.db import engine
from app.core.logger import app_logger
from app.models.models import ANPRData

def cleanup_duplicates_batch():
    """Clean up duplicates in batches to avoid long-running transactions."""
    
    app_logger.info("🧹 Starting ANPR duplicate cleanup process...")
    
    with Session(engine) as session:
        # First, get statistics about duplicates
        result = session.exec(text("""
            SELECT COUNT(*) as total_records,
                   COUNT(DISTINCT read_id) as unique_read_ids,
                   COUNT(*) - COUNT(DISTINCT read_id) as duplicate_count
            FROM anprdata
        """)).first()
        
        total_records = result.total_records
        unique_read_ids = result.unique_read_ids  
        duplicate_count = result.duplicate_count
        
        app_logger.info(f"📊 Database statistics:")
        app_logger.info(f"   • Total records: {total_records:,}")
        app_logger.info(f"   • Unique read_ids: {unique_read_ids:,}")
        app_logger.info(f"   • Duplicate records: {duplicate_count:,}")
        
        if duplicate_count == 0:
            app_logger.info("✅ No duplicates found. Database is clean!")
            return
        
        app_logger.info(f"🔧 Cleaning up {duplicate_count:,} duplicate records...")
        
        # Since there are foreign key constraints, we need to be more careful
        # First, update any alerts that reference duplicates to point to the primary record
        app_logger.info("🔄 Updating alert references to point to primary records...")
        
        # Update alerts to reference the earliest record for each read_id
        result = session.exec(text("""
            WITH primary_records AS (
                SELECT DISTINCT ON (read_id) id as primary_id, read_id
                FROM anprdata
                ORDER BY read_id, created_at ASC, id ASC
            ),
            duplicate_records AS (
                SELECT a.id as duplicate_id, pr.primary_id
                FROM anprdata a
                JOIN primary_records pr ON a.read_id = pr.read_id
                WHERE a.id != pr.primary_id
            )
            UPDATE anpralert 
            SET anpr_data_id = dr.primary_id
            FROM duplicate_records dr
            WHERE anpralert.anpr_data_id = dr.duplicate_id
        """))
        
        session.commit()
        app_logger.info("✅ Alert references updated successfully")
        
        # Now clean up duplicates in batches
        batch_size = 10000
        total_deleted = 0
        start_time = datetime.now()
        
        while True:
            # Delete duplicates in batches, keeping only the earliest record for each read_id
            # Exclude records that are still referenced by alerts (should be none after the update above)
            result = session.exec(text(f"""
                WITH duplicates_to_delete AS (
                    SELECT d.id FROM (
                        SELECT id, 
                               ROW_NUMBER() OVER (PARTITION BY read_id ORDER BY created_at ASC, id ASC) as rn
                        FROM anprdata
                    ) d
                    LEFT JOIN anpralert a ON d.id = a.anpr_data_id
                    WHERE d.rn > 1 AND a.anpr_data_id IS NULL
                    LIMIT {batch_size}
                )
                DELETE FROM anprdata 
                WHERE id IN (SELECT id FROM duplicates_to_delete)
            """))
            
            deleted_in_batch = result.rowcount
            total_deleted += deleted_in_batch
            
            session.commit()
            
            if deleted_in_batch == 0:
                break
                
            app_logger.info(f"   • Deleted {deleted_in_batch:,} duplicates in this batch (total: {total_deleted:,})")
            
            # Small delay between batches to avoid overwhelming the database
            time.sleep(0.1)
        
        duration = datetime.now() - start_time
        app_logger.info(f"✅ Cleanup completed!")
        app_logger.info(f"   • Total duplicates removed: {total_deleted:,}")
        app_logger.info(f"   • Duration: {duration}")
        if duration.total_seconds() > 0:
            app_logger.info(f"   • Deletion rate: {total_deleted / duration.total_seconds():.1f} records/second")
        
        # Get final statistics
        result = session.exec(text("""
            SELECT COUNT(*) as total_records,
                   COUNT(DISTINCT read_id) as unique_read_ids
            FROM anprdata
        """)).first()
        
        app_logger.info(f"📊 Final statistics:")
        app_logger.info(f"   • Total records: {result.total_records:,}")
        app_logger.info(f"   • Unique read_ids: {result.unique_read_ids:,}")
        app_logger.info(f"   • All records now have unique read_ids: {result.total_records == result.unique_read_ids}")

def add_unique_constraint():
    """Add unique constraint on read_id after cleanup."""
    app_logger.info("🔒 Adding unique constraint on read_id...")
    
    with Session(engine) as session:
        try:
            session.exec(text("ALTER TABLE anprdata ADD CONSTRAINT uq_anprdata_read_id UNIQUE (read_id);"))
            session.commit()
            app_logger.info("✅ Unique constraint added successfully!")
        except Exception as e:
            session.rollback()
            if "already exists" in str(e):
                app_logger.info("ℹ️ Unique constraint already exists.")
            else:
                app_logger.error(f"❌ Failed to add unique constraint: {e}")
                raise

if __name__ == "__main__":
    try:
        cleanup_duplicates_batch()
        add_unique_constraint()
        app_logger.info("🎉 ANPR duplicate cleanup process completed successfully!")
    except Exception as e:
        app_logger.error(f"❌ Cleanup process failed: {e}")
        raise
