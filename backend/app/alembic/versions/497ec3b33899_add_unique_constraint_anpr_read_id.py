"""add_unique_constraint_anpr_read_id

Revision ID: 497ec3b33899
Revises: 7e7f07738e18
Create Date: 2025-08-03 11:29:05.552687

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = '497ec3b33899'
down_revision = '7e7f07738e18'
branch_labels = None
depends_on = None


def upgrade():
    # Create a temporary index to speed up duplicate detection
    op.execute("CREATE INDEX IF NOT EXISTS idx_temp_anprdata_read_id_created_at ON anprdata (read_id, created_at);")
    
    # Clean up duplicates in smaller batches to avoid locking the table for too long
    # Keep only the record with the earliest created_at for each read_id
    op.execute("""
        DELETE FROM anprdata 
        WHERE id IN (
            SELECT id FROM (
                SELECT id, 
                       ROW_NUMBER() OVER (PARTITION BY read_id ORDER BY created_at ASC) as rn
                FROM anprdata
            ) ranked 
            WHERE rn > 1
        );
    """)
    
    # Drop the temporary index
    op.execute("DROP INDEX IF EXISTS idx_temp_anprdata_read_id_created_at;")
    
    # Add unique constraint on read_id column only if it doesn't exist
    op.execute("""
        DO $$ 
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint 
                WHERE conname = 'uq_anprdata_read_id'
            ) THEN
                ALTER TABLE anprdata ADD CONSTRAINT uq_anprdata_read_id UNIQUE (read_id);
            END IF;
        END $$;
    """)


def downgrade():
    # Remove the unique constraint
    op.drop_constraint('uq_anprdata_read_id', 'anprdata', type_='unique')
