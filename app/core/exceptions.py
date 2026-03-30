"""
Custom Exception Classes
Centralized error handling for the application
"""

from typing import Optional, Dict, Any


class SeaSenseException(Exception):
    """Base exception for SeaSense application"""
    
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class ConfigurationError(SeaSenseException):
    """Raised when configuration is invalid or missing"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=500, details=details)


class DataNotFoundError(SeaSenseException):
    """Raised when requested data is not found"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=404, details=details)


class ProcessingError(SeaSenseException):
    """Raised when data processing fails"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=500, details=details)


class ValidationError(SeaSenseException):
    """Raised when input validation fails"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=422, details=details)


class ExternalServiceError(SeaSenseException):
    """Raised when external service (OpenAI, etc.) fails"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=503, details=details)


class RateLimitError(SeaSenseException):
    """Raised when rate limit is exceeded"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=429, details=details)
