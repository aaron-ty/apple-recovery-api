from fastapi import APIRouter, HTTPException
from typing import List

from src.core.config import config
from src.domain.services.apple_search_service import AppleSearchService
from src.domain.services.captcha_service import CaptchaService
from src.domain.repositories.session_repository import SessionRepository
from src.infrastructure.http.apple_client import AppleClient
from src.infrastructure.http.captcha_client import TwoCaptchaClient
from src.infrastructure.parsers.apple_parser import AppleParser
from src.api.controllers.search_controller import SearchController
from src.api.v1.models.response import SearchResponse, SearchRequest

router = APIRouter()

# Dependency injection setup
def get_apple_search_service() -> AppleSearchService:
    apple_client = AppleClient()
    captcha_service = CaptchaService()
    session_repo = SessionRepository()
    parser = AppleParser()
    
    return AppleSearchService(
        apple_client=apple_client,
        captcha_service=captcha_service,
        session_repo=session_repo,
        parser=parser
    )

def get_search_controller() -> SearchController:
    apple_search_service = get_apple_search_service()
    return SearchController(apple_search_service)

@router.post("/search", response_model=SearchResponse)
async def search_queries(request: SearchRequest):
    """Search for Apple ID information for multiple queries"""
    try:
        controller = get_search_controller()
        return await controller.search_queries(request.queries)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": config.SERVICE_NAME}