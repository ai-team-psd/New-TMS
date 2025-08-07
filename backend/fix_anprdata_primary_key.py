#!/usr/bin/env python3
"""
Script to fix the anprdata table by adding the missing primary key constraint.
This will prepare the table for foreign key references in subsequent migrations.
"""

import sys
from sqlalchemy import create_engine, text
from sqlmodel import Session
from app.core.config import settings

def main():
    print("🔧 Fixing ANPR data table constraints...")
    
    # Create database connection
    engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
    
    try:
        with Session(engine) as session:
            print("\n1. Checking current table state...")
            
            # Check for NULL IDs first
            result = session.exec(text("SELECT COUNT(*) FROM anprdata WHERE id IS NULL"))
            null_count = result.fetchone()[0]
            
            if null_count > 0:
                print(f"⚠️ Found {null_count} records with NULL id values")
                print("   Generating UUIDs for NULL id values...")
                
                # First, enable uuid-ossp extension if needed
                try:
                    session.exec(text("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\""))
                    session.commit()
                    print("✅ UUID extension enabled")
                except Exception as e:
                    print(f"⚠️ Could not enable uuid-ossp extension: {e}")
                    print("   Trying alternative method...")
                
                # Update NULL IDs with new UUIDs
                try:
                    session.exec(text("""
                        UPDATE anprdata 
                        SET id = uuid_generate_v4() 
                        WHERE id IS NULL
                    """))
                    session.commit()
                    print(f"✅ Fixed {null_count} NULL id values")
                except Exception as e:
                    # Try alternative UUID generation
                    print(f"⚠️ uuid_generate_v4() failed: {e}")
                    print("   Trying alternative UUID generation...")
                    
                    try:
                        session.exec(text("""
                            UPDATE anprdata 
                            SET id = gen_random_uuid() 
                            WHERE id IS NULL
                        """))
                        session.commit()
                        print(f"✅ Fixed {null_count} NULL id values with gen_random_uuid()")
                    except Exception as e2:
                        print(f"❌ Alternative UUID generation also failed: {e2}")
                        print("   You may need to manually fix NULL ids before proceeding")
                        return False
            else:
                print("✅ No NULL id values found")
            
            # Check for duplicate IDs
            print("\n2. Checking for duplicate IDs...")
            result = session.exec(text("""
                SELECT id, COUNT(*) as count 
                FROM anprdata 
                GROUP BY id 
                HAVING COUNT(*) > 1
                LIMIT 5
            """))
            duplicates = result.fetchall()
            
            if duplicates:
                print(f"⚠️ Found duplicate id values:")
                for dup in duplicates:
                    print(f"     - ID {dup[0]}: {dup[1]} occurrences")
                
                print("   Removing duplicates (keeping first occurrence)...")
                session.exec(text("""
                    DELETE FROM anprdata a
                    USING anprdata b
                    WHERE a.created_at > b.created_at
                    AND a.id = b.id
                """))
                session.commit()
                print("✅ Duplicates removed")
            else:
                print("✅ No duplicate IDs found")
            
            # Now make id column NOT NULL
            print("\n3. Making id column NOT NULL...")
            try:
                session.exec(text("ALTER TABLE anprdata ALTER COLUMN id SET NOT NULL"))
                session.commit()
                print("✅ id column is now NOT NULL")
            except Exception as e:
                print(f"❌ Failed to make id column NOT NULL: {e}")
                return False
            
            # Add primary key constraint
            print("\n4. Adding primary key constraint...")
            try:
                session.exec(text("ALTER TABLE anprdata ADD CONSTRAINT anprdata_pkey PRIMARY KEY (id)"))
                session.commit()
                print("✅ Primary key constraint added successfully!")
            except Exception as e:
                print(f"❌ Failed to add primary key constraint: {e}")
                return False
            
            # Also fix other NOT NULL columns based on the original migration
            print("\n5. Fixing other column constraints...")
            try:
                # These should be NOT NULL based on the original migration
                session.exec(text("ALTER TABLE anprdata ALTER COLUMN cam_number SET NOT NULL"))
                session.exec(text("ALTER TABLE anprdata ALTER COLUMN plate_number SET NOT NULL"))
                session.exec(text("ALTER TABLE anprdata ALTER COLUMN created_at SET NOT NULL"))
                session.exec(text("ALTER TABLE anprdata ALTER COLUMN updated_at SET NOT NULL"))
                session.commit()
                print("✅ Column constraints fixed")
            except Exception as e:
                print(f"⚠️ Some column constraints could not be applied: {e}")
                # This is not critical, continue
            
            # Final verification
            print("\n6. Final verification...")
            result = session.exec(text("""
                SELECT constraint_name, constraint_type
                FROM information_schema.table_constraints
                WHERE table_name = 'anprdata' AND constraint_type = 'PRIMARY KEY'
            """))
            pkey_check = result.fetchall()
            
            if pkey_check:
                print("✅ Primary key constraint verified!")
                print(f"   Constraint name: {pkey_check[0][0]}")
                
                # Test foreign key creation
                try:
                    session.exec(text("""
                        CREATE TABLE test_fk_table (
                            id SERIAL PRIMARY KEY,
                            anpr_data_id UUID,
                            FOREIGN KEY(anpr_data_id) REFERENCES anprdata (id)
                        )
                    """))
                    session.exec(text("DROP TABLE test_fk_table"))
                    session.commit()
                    print("✅ Foreign key test passed!")
                except Exception as e:
                    print(f"❌ Foreign key test failed: {e}")
                    return False
                
                print("\n🎉 anprdata table is now ready for migrations!")
                return True
            else:
                print("❌ Primary key constraint verification failed!")
                return False
                
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if success:
        print("\n✅ SUCCESS! You can now run: alembic upgrade head")
        sys.exit(0)
    else:
        print("\n❌ FAILED! Please check the errors above and try again.")
        sys.exit(1)
