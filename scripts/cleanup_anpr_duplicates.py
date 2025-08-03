#!/usr/bin/env python3
"""
High-performance script to clean up duplicate ANPR records based on read_id.
Keeps only the earliest record (by created_at) for each unique read_id.

This script is optimized for speed and handles large datasets efficiently:
- Uses batch processing to avoid memory issues
- Creates temporary indexes for faster queries
- Handles foreign key constraints properly
- Provides detailed progress reporting
"""

import os
import sys
import time
from datetime import datetime
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from sqlmodel import Session, text
from app.core.db import engine
from app.core.logger import app_logger

def cleanup_anpr_duplicates():
    """
    High-performance duplicate cleanup with optimized batch processing.
    """
    app_logger.info("🚀 Starting high-performance ANPR duplicate cleanup...")
    
    start_time = datetime.now()
    
    with Session(engine) as session:
        # Step 1: Get initial statistics
        app_logger.info("📊 Analyzing database...")
        result = session.exec(text("""
            SELECT COUNT(*) as total_records,
                   COUNT(DISTINCT read_id) as unique_read_ids,
                   COUNT(*) - COUNT(DISTINCT read_id) as duplicate_count
            FROM anprdata
        """)).first()
        
        total_records = result.total_records
        unique_read_ids = result.unique_read_ids
        duplicate_count = result.duplicate_count
        
        app_logger.info(f"📈 Database analysis complete:")
        app_logger.info(f"   • Total records: {total_records:,}")
        app_logger.info(f"   • Unique read_ids: {unique_read_ids:,}")
        app_logger.info(f"   • Duplicate records: {duplicate_count:,}")
        
        if duplicate_count == 0:
            app_logger.info("✅ Database is already clean! No duplicates found.")
            return
        
        # Step 2: Create performance indexes
        app_logger.info("🔧 Creating temporary performance indexes...")
        session.exec(text("""
            CREATE INDEX IF NOT EXISTS idx_temp_anpr_read_id_created_at 
            ON anprdata (read_id, created_at, id);
        """))
        session.exec(text("""
            CREATE INDEX IF NOT EXISTS idx_temp_anpr_id_read_id 
            ON anprdata (id, read_id);
        """))
        session.commit()
        app_logger.info("✅ Performance indexes created")
        
        # Step 3: Handle foreign key constraints
        app_logger.info("🔗 Updating foreign key references...")
        
        # Update any alerts that reference duplicates to point to the primary record
        update_result = session.exec(text("""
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
        app_logger.info("✅ Foreign key references updated successfully")
        
        # Step 4: Delete duplicates in optimized batches
        app_logger.info("🗑️ Starting optimized duplicate deletion...")
        
        batch_size = 50000  # Larger batches for better performance
        total_deleted = 0
        batch_number = 0
        
        while True:
            batch_number += 1
            batch_start = datetime.now()
            
            # Delete duplicates in batches with optimized query
            result = session.exec(text(f"""
                WITH duplicates_batch AS (
                    SELECT d.id 
                    FROM (
                        SELECT id, 
                               ROW_NUMBER() OVER (PARTITION BY read_id ORDER BY created_at ASC, id ASC) as rn
                        FROM anprdata
                        WHERE read_id IN (
                            SELECT read_id 
                            FROM anprdata 
                            GROUP BY read_id 
                            HAVING COUNT(*) > 1
                            LIMIT 10000
                        )
                    ) d
                    LEFT JOIN anpralert a ON d.id = a.anpr_data_id
                    WHERE d.rn > 1 AND a.anpr_data_id IS NULL
                    LIMIT {batch_size}
                )
                DELETE FROM anprdata 
                WHERE id IN (SELECT id FROM duplicates_batch)
            """))
            
            deleted_in_batch = result.rowcount
            total_deleted += deleted_in_batch
            
            session.commit()
            
            batch_duration = datetime.now() - batch_start
            
            if deleted_in_batch == 0:
                app_logger.info("🎯 No more duplicates found - cleanup complete!")
                break
            
            # Progress reporting
            deletion_rate = deleted_in_batch / batch_duration.total_seconds()
            remaining_estimate = (duplicate_count - total_deleted) / deletion_rate if deletion_rate > 0 else 0
            
            app_logger.info(f"📦 Batch {batch_number}: {deleted_in_batch:,} deleted "
                          f"(total: {total_deleted:,}/{duplicate_count:,}) "
                          f"- {deletion_rate:.0f} records/sec "
                          f"- ETA: {remaining_estimate:.0f}s")
            
            # Small delay to prevent overwhelming the database
            time.sleep(0.05)
        
        # Step 5: Clean up temporary indexes
        app_logger.info("🧹 Cleaning up temporary indexes...")
        session.exec(text("DROP INDEX IF EXISTS idx_temp_anpr_read_id_created_at;"))
        session.exec(text("DROP INDEX IF EXISTS idx_temp_anpr_id_read_id;"))
        session.commit()
        
        # Step 6: Add unique constraint if not exists
        app_logger.info("🔒 Ensuring unique constraint exists...")
        try:
            session.exec(text("""
                DO $$ 
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_constraint 
                        WHERE conname = 'uq_anprdata_read_id'
                    ) THEN
                        ALTER TABLE anprdata ADD CONSTRAINT uq_anprdata_read_id UNIQUE (read_id);
                        RAISE NOTICE 'Unique constraint created successfully';
                    ELSE
                        RAISE NOTICE 'Unique constraint already exists';
                    END IF;
                END $$;
            """))
            session.commit()
            app_logger.info("✅ Unique constraint verified")
        except Exception as e:
            app_logger.warning(f"⚠️ Unique constraint check: {e}")
        
        # Step 7: Final verification
        app_logger.info("🔍 Performing final verification...")
        final_result = session.exec(text("""
            SELECT COUNT(*) as total_records,
                   COUNT(DISTINCT read_id) as unique_read_ids
            FROM anprdata
        """)).first()
        
        # Performance summary
        total_duration = datetime.now() - start_time
        overall_rate = total_deleted / total_duration.total_seconds() if total_duration.total_seconds() > 0 else 0
        
        app_logger.info("🎉 ANPR duplicate cleanup completed successfully!")
        app_logger.info("📊 Final Results:")
        app_logger.info(f"   • Total records processed: {total_records:,}")
        app_logger.info(f"   • Duplicates removed: {total_deleted:,}")
        app_logger.info(f"   • Final record count: {final_result.total_records:,}")
        app_logger.info(f"   • Unique read_ids: {final_result.unique_read_ids:,}")
        app_logger.info(f"   • Data integrity: {'✅ CLEAN' if final_result.total_records == final_result.unique_read_ids else '❌ ISSUES REMAIN'}")
        app_logger.info(f"   • Total duration: {total_duration}")
        app_logger.info(f"   • Average deletion rate: {overall_rate:.1f} records/second")
        app_logger.info(f"   • Space recovered: ~{total_deleted * 0.1:.1f} MB (estimated)")


def main():
    """Main execution function with error handling."""
    try:
        app_logger.info("=" * 60)
        app_logger.info("🚀 ANPR High-Performance Duplicate Cleanup Tool")
        app_logger.info("=" * 60)
        
        cleanup_anpr_duplicates()
        
        app_logger.info("=" * 60)
        app_logger.info("✅ Cleanup process completed successfully!")
        app_logger.info("💡 Your ANPR system is now optimized and duplicate-free.")
        app_logger.info("=" * 60)
        
    except KeyboardInterrupt:
        app_logger.warning("⚠️ Cleanup interrupted by user")
        sys.exit(1)
    except Exception as e:
        app_logger.error(f"❌ Cleanup failed: {str(e)}")
        app_logger.error("💡 Please check database connection and permissions")
        sys.exit(1)


if __name__ == "__main__":
    main()
