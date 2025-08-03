"""add_unique_constraint_anpr_read_id

Adds a unique constraint on the read_id column of the anprdata table 
to prevent duplicate ANPR records.

IMPORTANT: Before running this migration, execute the cleanup script:
    python scripts/cleanup_anpr_duplicates.py

This will remove any existing duplicates that would prevent the 
unique constraint from being created.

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
    # Add unique constraint on read_id column only if it doesn't exist
    # Note: Run scripts/cleanup_anpr_duplicates.py before applying this migration
    # to clean up any existing duplicates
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
