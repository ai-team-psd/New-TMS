"""add_anpr_aggregation_performance_indices

Revision ID: 3b734cc93b22
Revises: 95f2fabc0dcb
Create Date: 2025-08-11 13:59:03.673107

This migration adds performance indices for ANPR data aggregation:
- Composite indices on ANPRData for time-based queries
- Unique constraints on aggregation tables for duplicate prevention
- Partial index for recent data (commonly queried)
"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = '3b734cc93b22'
down_revision = '95f2fabc0dcb'
branch_labels = None
depends_on = None


def upgrade():
    """Create performance indices for ANPR aggregation."""
    
    # Index on ANPRData.created_at and cam_number for time-based queries
    # This is the most critical index for aggregation performance
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_anprdata_created_at_cam_number 
        ON anprdata (created_at, cam_number)
    """)
    
    # Partial index for recent data (last 7 days) - commonly queried
    # Note: Using a static approach instead of NOW() due to PostgreSQL IMMUTABLE requirement
    # This index will help with recent data queries, though it won't auto-update
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_anprdata_recent 
        ON anprdata (created_at, cam_number) 
        WHERE created_at >= '2024-01-01'::timestamp
    """)
    
    # Unique constraints on aggregation tables for duplicate prevention
    # These prevent the same time period from being aggregated twice
    
    # ANPRMinutely unique constraint
    op.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_anpr_minutely_unique 
        ON anprminutely (cam_number, created_at)
    """)
    
    # ANPRHourly unique constraint  
    op.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_anpr_hourly_unique 
        ON anprhourly (cam_number, created_at)
    """)
    
    # ANPRDaily unique constraint
    op.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_anpr_daily_unique 
        ON anprdaily (cam_number, created_at)
    """)
    
    # Additional index on ANPRData.cam_number for camera-specific queries
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_anprdata_cam_number 
        ON anprdata (cam_number)
    """)


def downgrade():
    """Remove the performance indices."""
    
    # Remove indices in reverse order
    op.execute("DROP INDEX IF EXISTS idx_anprdata_cam_number")
    op.execute("DROP INDEX IF EXISTS idx_anpr_daily_unique")
    op.execute("DROP INDEX IF EXISTS idx_anpr_hourly_unique") 
    op.execute("DROP INDEX IF EXISTS idx_anpr_minutely_unique")
    op.execute("DROP INDEX IF EXISTS idx_anprdata_recent")
    op.execute("DROP INDEX IF EXISTS idx_anprdata_created_at_cam_number")
