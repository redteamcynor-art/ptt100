from pydantic import BaseModel, Field, validator, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
from enum import Enum

class StatusType(str, Enum):
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    INFO = "info"
    PENDING = "pending"

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

# User Models
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    is_active: bool = True
    role: str = "user"

class UserCreate(UserBase):
    password: str
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

class UserResponse(UserBase):
    id: str
    created_at: datetime
    last_login: Optional[datetime] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

# Token Models
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class TokenData(BaseModel):
    email: Optional[str] = None

# Enhanced Status Check Models
class StatusCheckBase(BaseModel):
    client_name: str
    status: StatusType = StatusType.PENDING
    priority: Priority = Priority.MEDIUM
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}
    tags: List[str] = []

class StatusCheckCreate(StatusCheckBase):
    pass

class StatusCheckUpdate(BaseModel):
    client_name: Optional[str] = None
    status: Optional[StatusType] = None
    priority: Optional[Priority] = None
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None

class StatusCheck(StatusCheckBase):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str
    
class StatusCheckResponse(StatusCheck):
    pass

# Analytics Models
class StatusAnalytics(BaseModel):
    total_checks: int
    status_distribution: Dict[str, int]
    priority_distribution: Dict[str, int]
    recent_activity: List[Dict[str, Any]]
    success_rate: float
    average_resolution_time: Optional[float] = None

class ClientAnalytics(BaseModel):
    client_name: str
    total_checks: int
    status_distribution: Dict[str, int]
    last_check: Optional[datetime] = None
    success_rate: float

# Filter Models
class StatusCheckFilter(BaseModel):
    status: Optional[StatusType] = None
    priority: Optional[Priority] = None
    client_name: Optional[str] = None
    created_by: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    tags: Optional[List[str]] = None
    search: Optional[str] = None

# Pagination Models
class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)
    sort_by: str = "created_at"
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$")

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    size: int
    pages: int
    has_next: bool
    has_prev: bool

# Bulk Operations
class BulkStatusUpdate(BaseModel):
    ids: List[str]
    status: Optional[StatusType] = None
    priority: Optional[Priority] = None
    tags: Optional[List[str]] = None

class BulkOperationResult(BaseModel):
    success_count: int
    failed_count: int
    failed_ids: List[str]
    message: str