from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorDatabase
from .models import PaginatedResponse, StatusAnalytics, ClientAnalytics
import math

async def paginate_query(
    db_collection,
    filter_dict: Dict[str, Any],
    page: int,
    size: int,
    sort_by: str = "created_at",
    sort_order: str = "desc"
) -> Dict[str, Any]:
    """Paginate a database query."""
    skip = (page - 1) * size
    sort_direction = -1 if sort_order == "desc" else 1
    
    # Get total count
    total = await db_collection.count_documents(filter_dict)
    
    # Get paginated items
    cursor = db_collection.find(filter_dict).sort(sort_by, sort_direction).skip(skip).limit(size)
    items = await cursor.to_list(length=size)
    
    # Calculate pagination info
    pages = math.ceil(total / size) if total > 0 else 1
    has_next = page < pages
    has_prev = page > 1
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size,
        "pages": pages,
        "has_next": has_next,
        "has_prev": has_prev
    }

def build_filter_dict(filter_params: Dict[str, Any]) -> Dict[str, Any]:
    """Build MongoDB filter dictionary from filter parameters."""
    filter_dict = {}
    
    if filter_params.get("status"):
        filter_dict["status"] = filter_params["status"]
    
    if filter_params.get("priority"):
        filter_dict["priority"] = filter_params["priority"]
    
    if filter_params.get("client_name"):
        filter_dict["client_name"] = {"$regex": filter_params["client_name"], "$options": "i"}
    
    if filter_params.get("created_by"):
        filter_dict["created_by"] = filter_params["created_by"]
    
    if filter_params.get("date_from") or filter_params.get("date_to"):
        date_filter = {}
        if filter_params.get("date_from"):
            date_filter["$gte"] = filter_params["date_from"]
        if filter_params.get("date_to"):
            date_filter["$lte"] = filter_params["date_to"]
        filter_dict["created_at"] = date_filter
    
    if filter_params.get("tags"):
        filter_dict["tags"] = {"$in": filter_params["tags"]}
    
    if filter_params.get("search"):
        filter_dict["$text"] = {"$search": filter_params["search"]}
    
    return filter_dict

async def get_status_analytics(db: AsyncIOMotorDatabase) -> StatusAnalytics:
    """Get comprehensive status analytics."""
    pipeline = [
        {
            "$group": {
                "_id": None,
                "total_checks": {"$sum": 1},
                "status_counts": {
                    "$push": "$status"
                },
                "priority_counts": {
                    "$push": "$priority"
                }
            }
        }
    ]
    
    result = await db.status_checks.aggregate(pipeline).to_list(1)
    
    if not result:
        return StatusAnalytics(
            total_checks=0,
            status_distribution={},
            priority_distribution={},
            recent_activity=[],
            success_rate=0.0
        )
    
    data = result[0]
    
    # Calculate distributions
    status_distribution = {}
    for status in data["status_counts"]:
        status_distribution[status] = status_distribution.get(status, 0) + 1
    
    priority_distribution = {}
    for priority in data["priority_counts"]:
        priority_distribution[priority] = priority_distribution.get(priority, 0) + 1
    
    # Calculate success rate
    success_count = status_distribution.get("success", 0)
    total_checks = data["total_checks"]
    success_rate = (success_count / total_checks * 100) if total_checks > 0 else 0.0
    
    # Get recent activity
    recent_activity = await db.status_checks.find().sort("created_at", -1).limit(10).to_list(10)
    
    return StatusAnalytics(
        total_checks=total_checks,
        status_distribution=status_distribution,
        priority_distribution=priority_distribution,
        recent_activity=[{
            "id": str(item["_id"]) if "_id" in item else item.get("id"),
            "client_name": item["client_name"],
            "status": item["status"],
            "created_at": item["created_at"]
        } for item in recent_activity],
        success_rate=success_rate
    )

async def get_client_analytics(db: AsyncIOMotorDatabase, client_name: str) -> Optional[ClientAnalytics]:
    """Get analytics for a specific client."""
    pipeline = [
        {"$match": {"client_name": client_name}},
        {
            "$group": {
                "_id": None,
                "total_checks": {"$sum": 1},
                "status_counts": {"$push": "$status"},
                "last_check": {"$max": "$created_at"}
            }
        }
    ]
    
    result = await db.status_checks.aggregate(pipeline).to_list(1)
    
    if not result:
        return None
    
    data = result[0]
    
    # Calculate status distribution
    status_distribution = {}
    for status in data["status_counts"]:
        status_distribution[status] = status_distribution.get(status, 0) + 1
    
    # Calculate success rate
    success_count = status_distribution.get("success", 0)
    total_checks = data["total_checks"]
    success_rate = (success_count / total_checks * 100) if total_checks > 0 else 0.0
    
    return ClientAnalytics(
        client_name=client_name,
        total_checks=total_checks,
        status_distribution=status_distribution,
        last_check=data["last_check"],
        success_rate=success_rate
    )

def format_datetime(dt: datetime) -> str:
    """Format datetime for API responses."""
    return dt.isoformat() if dt else None

def parse_datetime(dt_str: str) -> Optional[datetime]:
    """Parse datetime string."""
    try:
        return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return None