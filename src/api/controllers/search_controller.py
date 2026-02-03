import logging
from typing import List, Dict, Any
import aiohttp
import json

from src.core.config import config
from src.domain.services.apple_search_service import AppleSearchService
from src.domain.entities.apple_account import AppleAccount
from src.api.v1.models.response import SferaResponse, SearchResponse
from src.domain.exceptions.apple_exceptions import (
    AppleServiceError,
    AppleAccountNotFound,
    SessionCaptchaDecodeError,
    SourceError,
    SourceParseError,
    InternalWorkerTimeout
)

class SearchController:
    """Controller for handling search operations"""
    
    def __init__(self, apple_search_service: AppleSearchService):
        self.apple_search_service = apple_search_service
        self.logger = logging.getLogger(__name__)
    
    async def search_queries(self, queries: List[str]) -> SearchResponse:
        """Process multiple queries and return standardized results"""
        results = []
        
        for query in queries:
            try:
                # Validate query type
                query_type = await self._validate_query_type(query)
                
                if query_type in ['email', 'phone']:
                    # Process with Apple service
                    apple_result = await self.apple_search_service.search_apple_id(query)
                    sfera_response = self._format_apple_response(apple_result, query)
                else:
                    # Unsupported type
                    sfera_response = self._format_unsupported_response(query, query_type)
                
                results.append(sfera_response)
                
            except AppleAccountNotFound as e:
                # Account not found is a valid business case, not an error
                self.logger.info(f"Account not found for query '{query}': {e.message}")
                results.append(self._format_not_found_response(query, e))
            except AppleServiceError as e:
                # Domain-specific errors with proper codes
                self.logger.error(f"Domain error processing query '{query}': {e.message}")
                results.append(self._format_domain_error_response(query, e))
            except Exception as e:
                # Unexpected errors
                self.logger.error(f"Unexpected error processing query '{query}': {e}")
                results.append(self._format_unexpected_error_response(query, e))
        
        return SearchResponse(results=results)
    
    async def _validate_query_type(self, query: str) -> str:
        """Validate query using external validator or fallback"""
        if config.VALIDATOR_URL:
            try:
                return await self._call_validator_service(query)
            except Exception as e:
                self.logger.warning(f"Validator service failed: {e}")
        
        # Fallback validation
        return self._fallback_validation(query)
    
    async def _call_validator_service(self, query: str) -> str:
        """Call the external validator service"""
        url = f"{config.VALIDATOR_URL}/api/vl/validate"
        payload = {"query": [query]}
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as response:
                if response.status != 200:
                    raise Exception(f"Validator returned status {response.status}")
                
                data = await response.json()
                return data[0]['body']['type']  # Assuming first item in response
    
    def _fallback_validation(self, query: str) -> str:
        """Fallback validation when validator service is unavailable"""
        import re
        
        # Email pattern
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if re.match(email_pattern, query):
            return 'email'
        
        # Phone pattern (Russian)
        phone_pattern = r'^(\+7|7|8)?[\s\-]?\(?[489][0-9]{2}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}$'
        cleaned_phone = re.sub(r'[\s\-\(\)]', '', query)
        if re.match(phone_pattern, cleaned_phone):
            return 'phone'
        
        return 'unknown'
    
    def _format_apple_response(self, account: AppleAccount, original_query: str) -> SferaResponse:
        """Format Apple account data into Sfera response format"""
        return SferaResponse(
            headers={"sender": config.SERVICE_NAME},
            body={
                "original_query": original_query,
                "account_found": account.result_code == "FOUND",
                "account_data": account.model_dump()
            },
            extra={
                "service": config.SERVICE_NAME,
                "result_code": account.result_code,
                "timestamp": account.model_dump().get('timestamp')
            }
        )
    
    def _format_unsupported_response(self, query: str, query_type: str) -> SferaResponse:
        """Format response for unsupported query types"""
        return SferaResponse(
            headers={"sender": config.SERVICE_NAME},
            body={
                "original_query": query,
                "account_found": False,
                "error": f"Unsupported query type: {query_type}"
            },
            extra={
                "service": config.SERVICE_NAME,
                "query_type": query_type,
                "supported_types": ["email", "phone"]
            }
        )
    
    def _format_error_response(self, query: str, error: str, error_details: Dict[str, Any] = None) -> SferaResponse:
        """Format error response with Apple service details"""
        body = {
            "original_query": query,
            "account_found": False,
            "error": error
        }
        
        # Add Apple service error details if available
        if error_details:
            if error_details.get("code"):
                body["apple_error_code"] = error_details["code"]
            if error_details.get("message"):
                body["apple_error_message"] = error_details["message"]
        
        extra = {
            "service": config.SERVICE_NAME,
            "error_type": "processing_error"
        }
        
        # Add error details to extra if available
        if error_details:
            extra["apple_error_details"] = error_details
        
        return SferaResponse(
            headers={"sender": config.SERVICE_NAME},
            body=body,
            extra=extra
        )
        
    def _format_not_found_response(self, query: str, error: AppleAccountNotFound) -> SferaResponse:
        """Format response for account not found (business case, not error)"""
        return SferaResponse(
            headers={"sender": config.SERVICE_NAME},
            body={
                "original_query": query,
                "account_found": False,
                "message": error.message,
                **error.details  # Include Apple service error details
            },
            extra={
                "service": config.SERVICE_NAME,
                "result_code": "NOT_FOUND",
                "error_code": error.error_code,
                **error.details
            }
        )
    
    def _format_domain_error_response(self, query: str, error: AppleServiceError) -> SferaResponse:
        """Format response for domain-specific errors"""
        body = {
            "original_query": query,
            "account_found": False,
            "error": error.message,
            "error_code": error.error_code
        }
        
        # Add Apple service details if available
        if error.details:
            body.update(error.details)
        
        return SferaResponse(
            headers={"sender": config.SERVICE_NAME},
            body=body,
            extra={
                "service": config.SERVICE_NAME,
                "error_type": type(error).__name__,
                "error_code": error.error_code,
                **error.details
            }
        )
    
    def _format_unexpected_error_response(self, query: str, error: Exception) -> SferaResponse:
        """Format response for unexpected errors"""
        return SferaResponse(
            headers={"sender": config.SERVICE_NAME},
            body={
                "original_query": query,
                "account_found": False,
                "error": "Internal service error",
                "error_details": str(error)
            },
            extra={
                "service": config.SERVICE_NAME,
                "error_type": "unexpected_error",
                "error_code": 599  # Unknown error code from legacy
            }
        )