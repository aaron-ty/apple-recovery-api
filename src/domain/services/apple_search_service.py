import logging
from typing import Dict, Any, Optional
from datetime import datetime
import asyncio

from src.core.config import config
from src.domain.entities.apple_account import AppleAccount
from src.domain.entities.captcha_task import CaptchaTask
from src.domain.repositories.session_repository import SessionRepository
from src.infrastructure.http.apple_client import AppleClient
from src.infrastructure.parsers.apple_parser import AppleParser
from src.domain.services.captcha_service import CaptchaService
from src.domain.exceptions.apple_exceptions import (
    InternalWorkerTimeout,
    SourceParseError,
    SessionCaptchaDecodeError,
    SourceError,
    AppleAccountNotFound
)

class AppleSearchService:
    """Domain service for Apple ID search operations - Fixed with legacy logic"""
    
    def __init__(
        self,
        apple_client: AppleClient,
        captcha_service: CaptchaService,
        session_repo: SessionRepository,
        parser: AppleParser
    ):
        self.apple_client = apple_client
        self.captcha_service = captcha_service
        self.session_repo = session_repo
        self.parser = parser
        self.logger = logging.getLogger(__name__)
    
    async def search_apple_id(self, search_data: str) -> AppleAccount:
        self.logger.info(f"Starting search for: {search_data}")
        
        try:
            # Get or create session with timeout
            session_data = await asyncio.wait_for(
                self._get_valid_session(),
                timeout=config.TASK_TIMEOUT
            )
            
            # Perform the search with timeout
            search_result = await asyncio.wait_for(
                self._perform_search(search_data, session_data),
                timeout=config.TASK_TIMEOUT
            )
            
            return AppleAccount.create_from_data(search_result)
            
        except asyncio.TimeoutError:
            self.logger.error("Search operation timed out")
            raise InternalWorkerTimeout("Search operation timed out")
        except (AppleAccountNotFound, SessionCaptchaDecodeError, SourceError, SourceParseError):
            # Re-raise domain-specific exceptions
            raise
        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            # Wrap unexpected errors
            raise SourceParseError(f"Unexpected error during search: {str(e)}")
    
    async def _get_valid_session(self) -> Dict[str, Any]:
        """Get valid session or create new one - Fixed session logic"""
        session_data = self.session_repo.get_session()
        
        if (not session_data or 
            not session_data.get('captcha_task') or 
            session_data['captcha_task'].is_expired(config.CAPTCHA_SOLUTION_LIFETIME)):
            
            self.logger.info("Creating new session...")
            session_data = await self._create_new_session()
            self.session_repo.save_session(session_data)
        
        return session_data
    
    async def _create_new_session(self) -> Dict[str, Any]:
        """Create new session with Apple - Fixed legacy preparation flow"""
        self.logger.info("Step 1. Getting main page info...")
        main_response = await self.apple_client.get_main_page()
        if main_response.status != 200:
            raise Exception("Failed to get main page")
        
        self.logger.info("Step 2. Getting form page info...")
        form_response = await self.apple_client.get_form_page()
        if form_response.status != 200:
            raise Exception("Failed to get form page")
        
        self.logger.info("Step 3. Getting captcha image...")
        captcha_response = await self.apple_client.get_captcha()
        self.logger.info("Step 3.5. getting captch response: ", captcha_response)
        
        self.logger.info(f"Step 4. Solving captcha image (timeout: {config.CAPTCHA_TIMEOUT}s)...")
        captcha_task = await self.captcha_service.solve_captcha(captcha_response)
        
        return {
            'cookies': self.apple_client.get_cookies(),
            'captcha_task': captcha_task,
            'captcha_src': captcha_response,
            'created_at': datetime.now()
        }
    
    async def _perform_search(self, search_data: str, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform the actual search with proper exception handling"""
        try:
            # Set session cookies
            self.apple_client.set_cookies(session_data['cookies'])
            
            # Submit search data with CAPTCHA
            captcha_task = session_data['captcha_task']
            captcha_src = session_data['captcha_src']
            
            self.logger.info("Step 5. Submitting search form with CAPTCHA...")
            response = await self.apple_client.submit_search_form(
                search_data=search_data,
                captcha_solution=captcha_task.solution,
                captcha_id=captcha_src.get('id', ''),
                captcha_token=captcha_src.get('token', '')
            )
            
            # Parse the response - this may raise domain exceptions
            parsed_data = await self.parser.parse(response)
            
            # Report CAPTCHA accuracy
            if captcha_task.task_id:
                await self.captcha_service.report_accuracy(
                    captcha_task.task_id, 
                    self.parser.was_captcha_correct(parsed_data)
                )
            
            # Don't clear session immediately - let it expire naturally
            self.session_repo.clear_session()  # ❌ Remove this line
            
            return parsed_data
            
        except Exception as e:
            # Clear session on any error to force fresh start next time
            self.session_repo.clear_session()
            raise
        
        
    async def prepare(self) -> bool:
        """Preparation method for legacy compatibility"""
        try:
            session_data = await self._create_new_session()
            self.session_repo.save_session(session_data)
            return True
        except Exception as e:
            self.logger.error(f"Preparation failed: {e}")
            return False