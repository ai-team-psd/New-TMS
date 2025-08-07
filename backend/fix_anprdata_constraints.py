#!/usr/bin/env python3
"""
Script to diagnose and fix ANPR data table constraints issues.
This script checks the anprdata table structure and fixes any missing constraints.
"""

import sys
from sqlalchemy import create_engine, text, MetaData, inspect
from sqlmodel import Session
from app.core.config import settings

def main():
    print("🔍 Diagnosing ANPR data table constraints...")
    
    # Create database connection
    engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
    
    try:
        with Session(engine) as session:
            # Check if anprdata table exists
            print("\n1. Checking if 'anprdata' table exists...")
            result = session.exec(text("""
                SELECT tablename 
                FROM pg_tables 
                WHERE tablename='anprdata'
            """))
            tables = result.fetchall()
            
            if not tables:
                print("❌ ERROR: 'anprdata' table does not exist!")
                print("   This table should have been created by migration f6264805f511")
                return False
            
            print("✅ 'anprdata' table exists")
            
            # Check table structure
            print("\n2. Checking 'anprdata' table structure...")
            result = session.exec(text("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name='anprdata' 
                ORDER BY ordinal_position
            """))
            columns = result.fetchall()
            
            print("   Columns:")
            id_column_exists = False
            for col in columns:
                print(f"     - {col[0]}: {col[1]} (nullable: {col[2]}, default: {col[3]})")
                if col[0] == 'id':
                    id_column_exists = True
            
            if not id_column_exists:
                print("❌ ERROR: 'id' column does not exist in 'anprdata' table!")
                return False
            
            print("✅ 'id' column exists")
            
            # Check constraints
            print("\n3. Checking 'anprdata' table constraints...")
            result = session.exec(text("""
                SELECT 
                    conname, 
                    contype,
                    CASE contype 
                        WHEN 'p' THEN 'PRIMARY KEY'
                        WHEN 'f' THEN 'FOREIGN KEY'
                        WHEN 'u' THEN 'UNIQUE'
                        WHEN 'c' THEN 'CHECK'
                        ELSE contype::text
                    END as constraint_type
                FROM pg_constraint 
                WHERE conrelid = (
                    SELECT oid 
                    FROM pg_class 
                    WHERE relname = 'anprdata'
                )
            """))
            constraints = result.fetchall()
            
            primary_key_exists = False
            print("   Constraints:")
            if not constraints:
                print("     No constraints found in pg_constraint table")
            for con in constraints:
                print(f"     - {con[0]}: {con[2]}")
                if con[1] == 'p':  # Primary key
                    primary_key_exists = True
            
            # Alternative check using information_schema
            print("\n   Alternative constraint check using information_schema...")
            result = session.exec(text("""
                SELECT constraint_name, constraint_type
                FROM information_schema.table_constraints
                WHERE table_name = 'anprdata'
            """))
            alt_constraints = result.fetchall()
            
            for con in alt_constraints:
                print(f"     - {con[0]}: {con[1]}")
                if con[1] == 'PRIMARY KEY':
                    primary_key_exists = True
            
            # Check if constraint exists but is broken
            print("\n   Checking if primary key constraint exists in system catalog...")
            result = session.exec(text("""
                SELECT c.conname, c.contype, c.convalidated
                FROM pg_constraint c
                JOIN pg_class t ON c.conrelid = t.oid
                WHERE t.relname = 'anprdata' AND c.conname = 'anprdata_pkey'
            """))
            pkey_info = result.fetchall()
            
            if pkey_info:
                pkey_name, pkey_type, is_validated = pkey_info[0]
                print(f"     Found constraint: {pkey_name}, type: {pkey_type}, validated: {is_validated}")
                if is_validated:
                    primary_key_exists = True
                else:
                    print("     ⚠️ Primary key constraint exists but is not validated!")
            
            if not primary_key_exists:
                print("❌ ERROR: No valid primary key constraint found on 'anprdata' table!")
                
                # Check if constraint name exists but needs to be dropped and recreated
                result = session.exec(text("""
                    SELECT conname FROM pg_constraint 
                    WHERE conname = 'anprdata_pkey'
                """))
                existing_pkey = result.fetchall()
                
                if existing_pkey:
                    print("   Found existing 'anprdata_pkey' constraint, attempting to drop and recreate...")
                    try:
                        session.exec(text("ALTER TABLE anprdata DROP CONSTRAINT anprdata_pkey"))
                        session.exec(text("ALTER TABLE anprdata ADD CONSTRAINT anprdata_pkey PRIMARY KEY (id)"))
                        session.commit()
                        print("✅ Primary key constraint recreated successfully!")
                        primary_key_exists = True
                    except Exception as e:
                        print(f"❌ Failed to recreate primary key constraint: {e}")
                        session.rollback()
                        return False
                else:
                    print("   Attempting to add primary key constraint...")
                    try:
                        # Add primary key constraint
                        session.exec(text("ALTER TABLE anprdata ADD CONSTRAINT anprdata_pkey PRIMARY KEY (id)"))
                        session.commit()
                        print("✅ Primary key constraint added successfully!")
                        primary_key_exists = True
                    except Exception as e:
                        print(f"❌ Failed to add primary key constraint: {e}")
                        session.rollback()
                        return False
            
            if primary_key_exists:
                print("✅ Primary key constraint exists and is valid")
            
            # Check if there are any data integrity issues
            print("\n4. Checking for data integrity issues...")
            
            # Check for NULL ids
            result = session.exec(text("SELECT COUNT(*) FROM anprdata WHERE id IS NULL"))
            null_ids = result.fetchone()
            if null_ids and null_ids[0] > 0:
                print(f"❌ ERROR: Found {null_ids[0]} records with NULL id values!")
                print("   These need to be fixed before adding constraints.")
                return False
            
            # Check for duplicate ids
            result = session.exec(text("""
                SELECT id, COUNT(*) as count 
                FROM anprdata 
                GROUP BY id 
                HAVING COUNT(*) > 1
                LIMIT 5
            """))
            duplicates = result.fetchall()
            if duplicates:
                print(f"❌ ERROR: Found duplicate id values in anprdata table!")
                print("   Sample duplicates:")
                for dup in duplicates:
                    print(f"     - ID {dup[0]}: {dup[1]} occurrences")
                print("   Run cleanup script to fix duplicates before proceeding.")
                return False
            
            print("✅ No data integrity issues found")
            
            # Test foreign key creation (dry run)
            print("\n5. Testing foreign key constraint creation...")
            try:
                # This is just a test - we'll rollback
                session.exec(text("""
                    CREATE TABLE test_fk_table (
                        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                        anpr_data_id UUID,
                        FOREIGN KEY(anpr_data_id) REFERENCES anprdata (id)
                    )
                """))
                session.exec(text("DROP TABLE test_fk_table"))
                session.rollback()  # Rollback the test
                print("✅ Foreign key constraint test passed!")
                
            except Exception as e:
                # Try without the UUID generation function
                try:
                    session.rollback()
                    session.exec(text("""
                        CREATE TABLE test_fk_table (
                            id SERIAL PRIMARY KEY,
                            anpr_data_id UUID,
                            FOREIGN KEY(anpr_data_id) REFERENCES anprdata (id)
                        )
                    """))
                    session.exec(text("DROP TABLE test_fk_table"))
                    session.rollback()  # Rollback the test
                    print("✅ Foreign key constraint test passed (without UUID generation)!")
                    
                except Exception as e2:
                    session.rollback()
                    print(f"❌ Foreign key constraint test failed: {e2}")
                    print("   Original error was:", str(e))
                    return False
            
            print("\n🎉 All checks passed! The anprdata table is ready for foreign key references.")
            return True
            
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if not success:
        print("\n💡 Recommendations:")
        print("   1. Check if all required migrations have been applied")
        print("   2. Run: alembic upgrade f6264805f511  # to ensure anprdata table is created")
        print("   3. If there are data integrity issues, run cleanup scripts first")
        print("   4. Then retry: alembic upgrade head")
        sys.exit(1)
    else:
        print("\n✅ Database is ready. You can now run: alembic upgrade head")
        sys.exit(0)
