from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
import os
import logging

logger = logging.getLogger(__name__)

class Database:
    client: Optional[AsyncIOMotorClient] = None
    database: Optional[AsyncIOMotorDatabase] = None

database = Database()

async def get_database() -> AsyncIOMotorDatabase:
    """Get database instance."""
    return database.database

async def connect_to_mongo():
    """Create database connection."""
    mongo_url = os.environ.get('MONGO_URL')
    db_name = os.environ.get('DB_NAME')
    
    if not mongo_url or not db_name:
        raise ValueError("MONGO_URL and DB_NAME environment variables are required")
    
    logger.info(f"Connecting to MongoDB at {mongo_url}")
    database.client = AsyncIOMotorClient(mongo_url)
    database.database = database.client[db_name]
    
    # Create indexes for better performance
    await create_indexes()
    logger.info("Connected to MongoDB successfully")

async def close_mongo_connection():
    """Close database connection."""
    if database.client:
        database.client.close()
        logger.info("Disconnected from MongoDB")

async def create_indexes():
    """Create database indexes for optimal performance."""
    if database.database is None:
        return
    
    # User indexes
    await database.database.users.create_index("email", unique=True)
    await database.database.users.create_index("created_at")
    
    # Status check indexes
    await database.database.status_checks.create_index("client_name")
    await database.database.status_checks.create_index("status")
    await database.database.status_checks.create_index("priority")
    await database.database.status_checks.create_index("created_at")
    await database.database.status_checks.create_index("created_by")
    await database.database.status_checks.create_index([("client_name", 1), ("created_at", -1)])
    await database.database.status_checks.create_index("tags")
    
    # Text search index
    await database.database.status_checks.create_index([
        ("client_name", "text"),
        ("description", "text"),
        ("tags", "text")
    ])
    
    logger.info("Database indexes created successfully")