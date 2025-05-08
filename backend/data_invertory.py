from datetime import datetime, timedelta
from app.core.config import settings
from pymongo import MongoClient
from sqlmodel import create_engine, Session
from app.models.models import ANPRMinutely
import concurrent.futures

engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))

client = MongoClient(settings.MONGO_URI)
db = client[settings.MONGO_DB]

# Set time range
start_time = datetime(2023, 5, 12, 0, 0, 0)
# Calculate minutes from start_time until now
current_time = datetime.now()
minutes_span = int((current_time - start_time).total_seconds() / 60)
# for i in range(minutes_span):
#     t_start = start_time + timedelta(minutes=i)
#     t_end = t_start + timedelta(minutes=1)
#     print(t_start, t_end)

# Get all collection names (assumes names like "1", "2", "3", etc.)
collections = db.list_collection_names()
collections.sort()

BATCH_SIZE = 1000  # Number of records to insert at once
MAX_WORKERS = 5  # Limit the number of concurrent threads

def process_collection(collection_name):
    # Create thread-local DB connection and session
    thread_client = MongoClient(settings.MONGO_URI)
    thread_db = thread_client[settings.MONGO_DB]
    collection = thread_db[collection_name]
    
    thread_engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
    
    with Session(thread_engine) as session:
        print(f"\n📂 Processing Collection: {collection_name}")
        
        batch = []
        processed = 0
        
        for i in range(minutes_span):
            t_start = start_time + timedelta(minutes=i)
            t_end = t_start + timedelta(minutes=1)
            count = collection.count_documents({
                "date": {
                    "$gte": t_start,
                    "$lt": t_end
                }
            })
            
            # Only process intervals that have data
            if count > 0:
                print(f"{t_start} → {count} docs for 📂 {collection_name}")
                
            anpr_minutely = ANPRMinutely(
                cam_number=int(collection_name),
                count=count,
                created_at=t_start,
                updated_at=t_start
            )
            batch.append(anpr_minutely)
            processed += 1
            
            # Bulk insert when batch size is reached
            if len(batch) >= BATCH_SIZE:
                print(f"Inserting batch of {len(batch)} records for collection {collection_name}...")
                session.bulk_save_objects(batch)
                session.commit()
                batch = []
        
        # Insert any remaining records in the batch
        if len(batch) > 0:
            print(f"Inserting final batch of {len(batch)} records for collection {collection_name}...")
            session.bulk_save_objects(batch)
            session.commit()
            
        print(f"✅ Processed {processed} records for collection {collection_name}")
    
    # Close thread connections
    thread_client.close()
    return collection_name, processed

# Use ThreadPoolExecutor to limit concurrent threads
with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    # Start the threads and save the futures
    future_to_collection = {executor.submit(process_collection, collection_name): collection_name for collection_name in collections}
    
    # Process results as they complete
    for future in concurrent.futures.as_completed(future_to_collection):
        collection_name = future_to_collection[future]
        try:
            collection_name, processed = future.result()
            print(f"🏁 Collection {collection_name} completed with {processed} records processed")
        except Exception as exc:
            print(f"❌ Collection {collection_name} generated an exception: {exc}")

print("🎉 Data migration completed!")

