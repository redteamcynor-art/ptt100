from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.requests import Request
import logging

logger = logging.getLogger(__name__)

class CustomHTTPException(HTTPException):
    """Custom HTTP exception with additional context."""
    def __init__(self, status_code: int, detail: str, context: dict = None):
        super().__init__(status_code=status_code, detail=detail)
        self.context = context or {}

class ValidationError(CustomHTTPException):
    """Validation error exception."""
    def __init__(self, detail: str, context: dict = None):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=detail,
            context=context
        )

class NotFoundError(CustomHTTPException):
    """Resource not found exception."""
    def __init__(self, resource: str, identifier: str = None):
        detail = f"{resource} not found"
        if identifier:
            detail += f" with identifier: {identifier}"
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
            context={"resource": resource, "identifier": identifier}
        )

class AuthenticationError(CustomHTTPException):
    """Authentication error exception."""
    def __init__(self, detail: str = "Authentication failed"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            context={"error_type": "authentication"}
        )

class AuthorizationError(CustomHTTPException):
    """Authorization error exception."""
    def __init__(self, detail: str = "Insufficient permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            context={"error_type": "authorization"}
        )

class ConflictError(CustomHTTPException):
    """Resource conflict exception."""
    def __init__(self, detail: str, context: dict = None):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail,
            context=context
        )

async def custom_http_exception_handler(request: Request, exc: CustomHTTPException):
    """Custom exception handler for CustomHTTPException."""
    logger.error(f"Custom HTTP Exception: {exc.detail} - Context: {exc.context}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "message": exc.detail,
                "type": type(exc).__name__,
                "context": exc.context,
                "path": str(request.url.path)
            }
        }
    )

async def general_exception_handler(request: Request, exc: Exception):
    """General exception handler for unexpected errors."""
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "message": "Internal server error",
                "type": "InternalServerError",
                "path": str(request.url.path)
            }
        }
    )