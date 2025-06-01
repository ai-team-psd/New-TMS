from app.core.config import settings
from app.__version__ import __version__
from motor import motor_asyncio, core
from odmantic import AIOEngine
from pymongo.driver_info import DriverInfo
from pymongo import MongoClient
import logging

logger = logging.getLogger(__name__)

DRIVER_INFO = DriverInfo(name="tms-mongodb", version=__version__)


class _MongoClientSingleton:
    mongo_client: motor_asyncio.AsyncIOMotorClient | None
    engine: AIOEngine

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(_MongoClientSingleton, cls).__new__(cls)
            cls.instance.mongo_client = motor_asyncio.AsyncIOMotorClient(
                settings.MONGO_URI, driver=DRIVER_INFO
            )
            cls.instance.engine = AIOEngine(client=cls.instance.mongo_client, database=settings.MONGO_DB)
        return cls.instance


def MongoDatabase() -> core.AgnosticDatabase:
    return _MongoClientSingleton().mongo_client[settings.MONGO_DB]


def get_engine() -> AIOEngine:
    return _MongoClientSingleton().engine


async def ping():
    """Async MongoDB connectivity check."""
    try:
        await MongoDatabase().command("ping")
        return True
    except Exception as e:
        logger.error(f"MongoDB async ping failed: {str(e)}")
        return False


def check_mongo_connectivity(timeout_ms: int = 5000) -> tuple[bool, str]:
    """
    Synchronous MongoDB connectivity check.
    
    Args:
        timeout_ms: Connection timeout in milliseconds
        
    Returns:
        tuple[bool, str]: (is_connected, message)
    """
    client = None
    try:
        # Create a synchronous client with timeout
        client = MongoClient(
            settings.MONGO_URI, 
            serverSelectionTimeoutMS=timeout_ms,
            connectTimeoutMS=timeout_ms
        )
        
        # Test connection with a simple ping
        client.admin.command('ping')
        
        # Test if the specified database exists and is accessible
        db = client[settings.MONGO_DB]
        collections = db.list_collection_names()
        
        logger.info(f"✅ MongoDB connection successful. Database '{settings.MONGO_DB}' has {len(collections)} collections")
        return True, f"Connected successfully. Found {len(collections)} collections in database '{settings.MONGO_DB}'"
        
    except Exception as e:
        error_msg = f"Failed to connect to MongoDB: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return False, error_msg
        
    finally:
        if client:
            try:
                client.close()
            except Exception as close_error:
                logger.warning(f"Error closing MongoDB connection: {str(close_error)}")


def get_mongo_collections_info() -> dict:
    """
    Get information about MongoDB collections including camera collections.
    
    Returns:
        dict: Information about collections including camera collections
    """
    client = None
    try:
        client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)
        db = client[settings.MONGO_DB]
        
        all_collections = db.list_collection_names()
        camera_collections = []
        other_collections = []
        
        for coll_name in all_collections:
            try:
                # Try to convert collection name to integer (camera number)
                cam_number = int(coll_name)
                camera_collections.append(cam_number)
            except ValueError:
                other_collections.append(coll_name)
        
        # Sort camera collections numerically
        camera_collections.sort()
        
        return {
            "total_collections": len(all_collections),
            "camera_collections": camera_collections,
            "other_collections": other_collections,
            "camera_count": len(camera_collections)
        }
        
    except Exception as e:
        logger.error(f"Error getting MongoDB collections info: {str(e)}")
        return {
            "total_collections": 0,
            "camera_collections": [],
            "other_collections": [],
            "camera_count": 0,
            "error": str(e)
        }
        
    finally:
        if client:
            try:
                client.close()
            except Exception as close_error:
                logger.warning(f"Error closing MongoDB connection: {str(close_error)}")


__all__ = ["MongoDatabase", "ping", "check_mongo_connectivity", "get_mongo_collections_info"]