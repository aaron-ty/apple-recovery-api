from pydantic import BaseModel
from typing import Any, Dict, List, Optional
from datetime import datetime

class SferaResponse(BaseModel):
    """Standardized response format for Sfera system"""
    headers: Dict[str, str]
    body: Dict[str, Any]
    extra: Dict[str, Any]

class SearchResponse(BaseModel):
    """Search API response"""
    results: List[SferaResponse]
    
class SearchRequest(BaseModel):
    """Search request model"""
    queries: List[str]
    
class ValidationResult(BaseModel):
    """Validator service response model"""
    headers: Dict[str, str]
    body: Dict[str, Any]
    extra: Dict[str, Any]

class AppleSearchRequest(BaseModel):
    """Search request model"""
    query: List[str]

class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    service: str
    timestamp: int

class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: Optional[str] = None
    timestamp: int
    
