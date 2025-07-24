"""add_critical_indexes_for_plate_matching

Revision ID: 7e7f07738e18
Revises: 7bec73560bc5
Create Date: 2024-01-08 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7e7f07738e18'
down_revision = '7bec73560bc5'
branch_labels = None
depends_on = None


def upgrade():
    """Add critical indexes for ANPR plate number matching performance."""
    
    # ================================================================
    # CRITICAL INDEXES FOR VEHICLE PLATE MATCHING
    # ================================================================
    
    # Primary Index: Expression index on concatenated plate number
    # This is THE MOST CRITICAL index for matching ANPRData.plate_number 
    # against Vehicles.plat_num_extid + '-' + Vehicles.plat_num
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_vehicles_full_plate 
        ON vehicles ((plat_num_extid || '-' || plat_num))
    ''')
    
    # Case-insensitive Index: For case-insensitive matching
    # Handles cases where plate numbers might have different cases
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_vehicles_full_plate_lower 
        ON vehicles (LOWER(plat_num_extid || '-' || plat_num))
    ''')
    
    # Partial Index: Only for non-NULL values (performance optimization)
    # This index is smaller and faster for the common case
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_vehicles_full_plate_not_null 
        ON vehicles ((plat_num_extid || '-' || plat_num)) 
        WHERE plat_num_extid IS NOT NULL AND plat_num IS NOT NULL
    ''')
    
    # Individual field indexes (for fallback queries)
    # These help with queries that might filter on individual components
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_vehicles_plat_num_extid_btree 
        ON vehicles (plat_num_extid)
    ''')
    
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_vehicles_plat_num_btree 
        ON vehicles (plat_num)
    ''')
    
    # ================================================================
    # ANPR DATA INDEXES FOR ALERT PROCESSING
    # ================================================================
    
    # Index on plate_number for fast lookups during alert processing
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_anprdata_plate_number_btree 
        ON anprdata (plate_number)
    ''')
    
    # Case-insensitive index for ANPR data plate numbers
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_anprdata_plate_number_lower 
        ON anprdata (LOWER(plate_number))
    ''')
    
    # Composite index for time-based queries with plate numbers
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_anprdata_plate_created_at 
        ON anprdata (plate_number, created_at DESC)
    ''')
    
    # ================================================================
    # ALERT PROCESSING PERFORMANCE INDEXES
    # ================================================================
    
    # Index for finding unprocessed ANPR data
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_anprdata_created_at_desc 
        ON anprdata (created_at DESC)
    ''')
    
    # Index for camera-based queries
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_anprdata_cam_number_created_at 
        ON anprdata (cam_number, created_at DESC)
    ''')


def downgrade():
    """Remove the critical indexes."""
    
    # Remove vehicle plate matching indexes
    op.execute('DROP INDEX IF EXISTS idx_vehicles_full_plate')
    op.execute('DROP INDEX IF EXISTS idx_vehicles_full_plate_lower')
    op.execute('DROP INDEX IF EXISTS idx_vehicles_full_plate_not_null')
    op.execute('DROP INDEX IF EXISTS idx_vehicles_plat_num_extid_btree')
    op.execute('DROP INDEX IF EXISTS idx_vehicles_plat_num_btree')
    
    # Remove ANPR data indexes
    op.execute('DROP INDEX IF EXISTS idx_anprdata_plate_number_btree')
    op.execute('DROP INDEX IF EXISTS idx_anprdata_plate_number_lower')
    op.execute('DROP INDEX IF EXISTS idx_anprdata_plate_created_at')
    op.execute('DROP INDEX IF EXISTS idx_anprdata_created_at_desc')
    op.execute('DROP INDEX IF EXISTS idx_anprdata_cam_number_created_at')
