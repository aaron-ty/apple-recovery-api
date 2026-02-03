from typing import Optional, Dict, Any

class AppleServiceError(Exception):
    """Base exception for all Apple service errors"""
    def __init__(self, message: str, error_code: int = 500, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)

class SessionCaptchaDecodeError(AppleServiceError):
    """CAPTCHA solution was incorrect"""
    def __init__(self, message: str = "CAPTCHA solution was incorrect", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 526, details)

class SourceParseError(AppleServiceError):
    """Error parsing Apple response"""
    def __init__(self, message: str = "Error parsing Apple response", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 527, details)

class SourceError(AppleServiceError):
    """Apple service error occurred"""
    def __init__(self, message: str = "Apple service error occurred", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 530, details)

class AppleAccountNotFound(AppleServiceError):
    """Apple ID not found or not supported"""
    def __init__(self, message: str = "Apple ID not found", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 204, details)  # 204 for "No Content" like legacy

class InternalWorkerTimeout(AppleServiceError):
    """Search operation timed out"""
    def __init__(self, message: str = "Search operation timed out", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 510, details)

class SourceIncorrectDataError(AppleServiceError):
    """Source cannot process the provided data"""
    def __init__(self, message: str = "Source cannot process the provided data", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 505, details)