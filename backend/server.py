from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import os
import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Import our modules
from database import connect_to_mongo, close_mongo_connection, get_database
from models import (
    StatusCheck, StatusCheckCreate, StatusCheckUpdate, StatusCheckResponse,
    UserCreate, UserResponse, UserLogin, Token,
    StatusAnalytics, ClientAnalytics, PaginatedResponse,
    StatusCheckFilter, PaginationParams, BulkStatusUpdate, BulkOperationResult,
    StatusType, Priority
)
from auth import (
    authenticate_user, create_access_token, get_current_active_user,
    get_password_hash, ACCESS_TOKEN_EXPIRE_MINUTES
)
from exceptions import (
    CustomHTTPException, NotFoundError, ConflictError, ValidationError,
    custom_http_exception_handler, general_exception_handler
)
from utils import paginate_query, build_filter_dict, get_status_analytics, get_client_analytics

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Lifespan manager for startup and shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    logger.info("Application startup complete")
    yield
    # Shutdown
    await close_mongo_connection()
    logger.info("Application shutdown complete")

# Create FastAPI app
app = FastAPI(
    title="Status Check Management API",
    description="Professional status check management system with analytics",
    version="2.0.0",
    lifespan=lifespan
)

# Create API router
api_router = APIRouter(prefix="/api/v1")
security = HTTPBearer()

# Add exception handlers
app.add_exception_handler(CustomHTTPException, custom_http_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@api_router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0"
    }

# Authentication endpoints
@api_router.post("/auth/register", response_model=UserResponse)
async def register_user(
    user_data: UserCreate,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Register a new user."""
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise ConflictError("User with this email already exists")
    
    # Create new user
    user_dict = user_data.dict()
    user_dict["password"] = get_password_hash(user_data.password)
    user_dict["id"] = str(uuid.uuid4())
    user_dict["created_at"] = datetime.utcnow()
    user_dict["last_login"] = None
    
    await db.users.insert_one(user_dict)
    
    # Remove password from response
    del user_dict["password"]
    return UserResponse(**user_dict)

@api_router.post("/auth/login", response_model=Token)
async def login(
    user_credentials: UserLogin,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """User login."""
    user = await authenticate_user(db, user_credentials.email, user_credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["email"]}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

@api_router.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: UserResponse = Depends(get_current_active_user)
):
    """Get current user information."""
    return current_user

# Status Check endpoints
@api_router.post("/status-checks", response_model=StatusCheckResponse)
async def create_status_check(
    status_data: StatusCheckCreate,
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Create a new status check."""
    status_dict = status_data.dict()
    status_dict["id"] = str(uuid.uuid4())
    status_dict["created_at"] = datetime.utcnow()
    status_dict["updated_at"] = datetime.utcnow()
    status_dict["created_by"] = current_user.email
    
    status_obj = StatusCheck(**status_dict)
    await db.status_checks.insert_one(status_obj.dict())
    
    return StatusCheckResponse(**status_obj.dict())

@api_router.get("/status-checks", response_model=PaginatedResponse)
async def get_status_checks(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    sort_by: str = Query("created_at", description="Sort field"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order"),
    status: Optional[StatusType] = Query(None, description="Filter by status"),
    priority: Optional[Priority] = Query(None, description="Filter by priority"),
    client_name: Optional[str] = Query(None, description="Filter by client name"),
    date_from: Optional[datetime] = Query(None, description="Filter from date"),
    date_to: Optional[datetime] = Query(None, description="Filter to date"),
    search: Optional[str] = Query(None, description="Search in text fields"),
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get paginated status checks with filtering."""
    # Build filter parameters
    filter_params = {
        "status": status,
        "priority": priority,
        "client_name": client_name,
        "date_from": date_from,
        "date_to": date_to,
        "search": search
    }
    
    # Remove None values
    filter_params = {k: v for k, v in filter_params.items() if v is not None}
    
    # Build MongoDB filter
    filter_dict = build_filter_dict(filter_params)
    
    # Get paginated results
    result = await paginate_query(
        db.status_checks, filter_dict, page, size, sort_by, sort_order
    )
    
    # Convert items to response models
    items = [StatusCheckResponse(**item) for item in result["items"]]
    
    return PaginatedResponse(
        items=items,
        total=result["total"],
        page=result["page"],
        size=result["size"],
        pages=result["pages"],
        has_next=result["has_next"],
        has_prev=result["has_prev"]
    )

@api_router.get("/status-checks/{status_id}", response_model=StatusCheckResponse)
async def get_status_check(
    status_id: str,
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get a specific status check."""
    status_check = await db.status_checks.find_one({"id": status_id})
    if not status_check:
        raise NotFoundError("Status check", status_id)
    
    return StatusCheckResponse(**status_check)

@api_router.put("/status-checks/{status_id}", response_model=StatusCheckResponse)
async def update_status_check(
    status_id: str,
    status_data: StatusCheckUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Update a status check."""
    # Check if status check exists
    existing_check = await db.status_checks.find_one({"id": status_id})
    if not existing_check:
        raise NotFoundError("Status check", status_id)
    
    # Prepare update data
    update_data = {k: v for k, v in status_data.dict().items() if v is not None}
    update_data["updated_at"] = datetime.utcnow()
    
    # Update in database
    await db.status_checks.update_one(
        {"id": status_id},
        {"$set": update_data}
    )
    
    # Get updated document
    updated_check = await db.status_checks.find_one({"id": status_id})
    return StatusCheckResponse(**updated_check)

@api_router.delete("/status-checks/{status_id}")
async def delete_status_check(
    status_id: str,
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Delete a status check."""
    result = await db.status_checks.delete_one({"id": status_id})
    if result.deleted_count == 0:
        raise NotFoundError("Status check", status_id)
    
    return {"message": "Status check deleted successfully"}

# Bulk operations
@api_router.post("/status-checks/bulk-update", response_model=BulkOperationResult)
async def bulk_update_status_checks(
    bulk_data: BulkStatusUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Bulk update status checks."""
    if not bulk_data.ids:
        raise ValidationError("No IDs provided for bulk update")
    
    # Prepare update data
    update_data = {}
    if bulk_data.status:
        update_data["status"] = bulk_data.status
    if bulk_data.priority:
        update_data["priority"] = bulk_data.priority
    if bulk_data.tags is not None:
        update_data["tags"] = bulk_data.tags
    
    update_data["updated_at"] = datetime.utcnow()
    
    # Perform bulk update
    result = await db.status_checks.update_many(
        {"id": {"$in": bulk_data.ids}},
        {"$set": update_data}
    )
    
    success_count = result.modified_count
    failed_count = len(bulk_data.ids) - success_count
    failed_ids = []
    
    if failed_count > 0:
        # Find which IDs failed
        updated_docs = await db.status_checks.find(
            {"id": {"$in": bulk_data.ids}}, {"id": 1}
        ).to_list(None)
        updated_ids = {doc["id"] for doc in updated_docs}
        failed_ids = [id for id in bulk_data.ids if id not in updated_ids]
    
    return BulkOperationResult(
        success_count=success_count,
        failed_count=failed_count,
        failed_ids=failed_ids,
        message=f"Updated {success_count} status checks successfully"
    )

# Analytics endpoints
@api_router.get("/analytics/status", response_model=StatusAnalytics)
async def get_status_analytics_endpoint(
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get comprehensive status analytics."""
    return await get_status_analytics(db)

@api_router.get("/analytics/clients/{client_name}", response_model=ClientAnalytics)
async def get_client_analytics_endpoint(
    client_name: str,
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get analytics for a specific client."""
    analytics = await get_client_analytics(db, client_name)
    if not analytics:
        raise NotFoundError("Client analytics", client_name)
    
    return analytics

@api_router.get("/analytics/clients", response_model=List[ClientAnalytics])
async def get_all_clients_analytics(
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get analytics for all clients."""
    # Get distinct client names
    client_names = await db.status_checks.distinct("client_name")
    
    analytics_list = []
    for client_name in client_names:
        analytics = await get_client_analytics(db, client_name)
        if analytics:
            analytics_list.append(analytics)
    
    return analytics_list

# Legacy endpoints for backward compatibility
@api_router.get("/")
async def root():
    """Root endpoint for backward compatibility."""
    return {
        "message": "Status Check Management API v2.0",
        "status": "operational",
        "features": [
            "Authentication & Authorization",
            "Advanced Status Check Management",
            "Real-time Analytics",
            "Bulk Operations",
            "Advanced Filtering & Search"
        ]
    }

@api_router.post("/status", response_model=StatusCheckResponse)
async def create_status_legacy(
    status_data: StatusCheckCreate,
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Legacy endpoint for creating status checks."""
    return await create_status_check(status_data, current_user, db)

@api_router.get("/status", response_model=List[StatusCheckResponse])
async def get_status_legacy(
    current_user: UserResponse = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Legacy endpoint for getting status checks."""
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheckResponse(**status_check) for status_check in status_checks]

# Include the router in the main app
app.include_router(api_router)

# Add a catch-all for API v1 compatibility
app.mount("/api", api_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)