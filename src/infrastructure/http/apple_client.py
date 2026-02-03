import aiohttp
import logging
from typing import Dict, Any, Optional
from src.core.config import config

class AppleClient:
    """Infrastructure service for Apple HTTP interactions - FIXED"""
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.cookies: Dict[str, str] = {}
        self.logger = logging.getLogger(__name__)
    
    def _get_base_headers(self) -> Dict[str, str]:
        """Base headers used for all requests"""
        return {
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Connection": "keep-alive",
            "Sec-Fetch-Site": "same-origin",
            "sec-ch-ua": '"Not=A?Brand";v="99", "Chromium";v="118"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"macOS"',
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        }
    
    async def _ensure_session(self):
        """Ensure we have an active session WITHOUT predefined headers"""
        if not self.session or self.session.closed:
            # Don't set default headers - we'll pass them per request
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30)
            )
    
    async def get_main_page(self) -> aiohttp.ClientResponse:
        """Get Apple's main recovery page"""
        await self._ensure_session()
        
        headers = {
            **self._get_base_headers(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        }
        
        self.logger.info("Getting main page from: %s", config.APPLE_BASE_URL)
        
        async with self.session.get(
            config.APPLE_BASE_URL, 
            headers=headers
        ) as response:
            self._update_cookies(response)
            self.logger.info("Main page status: %s", response.status)
            return response
    
    async def get_form_page(self) -> aiohttp.ClientResponse:
        """Get the recovery form page"""
        await self._ensure_session()
        
        headers = {
            **self._get_base_headers(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "Referer": config.APPLE_BASE_URL,
        }
        
        # Apply cookies before request
        cookie_header = self._format_cookies()
        if cookie_header:
            headers["Cookie"] = cookie_header
        
        self.logger.info("Getting form page from: %s", config.APPLE_FORM_URL)
        
        async with self.session.get(
            config.APPLE_FORM_URL, 
            headers=headers
        ) as response:
            self._update_cookies(response)
            self.logger.info("Form page status: %s", response.status)
            return response
    
    async def get_captcha(self) -> Dict[str, Any]:
        """Get CAPTCHA image from Apple - FIXED to handle 401 with data"""
        await self._ensure_session()
        
        headers = {
            **self._get_base_headers(),
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Referer": config.APPLE_FORM_URL,
            "X-Requested-With": "XMLHttpRequest",
        }
        
        # Apply cookies before request
        cookie_header = self._format_cookies()
        if cookie_header:
            headers["Cookie"] = cookie_header
        
        params = {"captchaType": "IMAGE"}
        
        self.logger.info("Getting CAPTCHA from: %s", config.APPLE_CAPTCHA_URL)
        self.logger.info("Using cookies: %s", self.cookies)
        
        # FIX: Read response body INSIDE the context manager
        async with self.session.get(
            config.APPLE_CAPTCHA_URL, 
            params=params,
            headers=headers
        ) as response:
            # Update cookies first
            self._update_cookies(response)
            
            # Read the response body BEFORE exiting context
            try:
                # Read as text first to see what we get
                response_text = await response.text()
                self.logger.info("CAPTCHA response (status %s): %s", 
                            response.status, response_text[:200])
                
                # Try to parse as JSON
                import json
                response_data = json.loads(response_text)
                
                # Check if we have valid CAPTCHA data (Apple returns 401 but includes data)
                if "payload" in response_data and "content" in response_data.get("payload", {}):
                    self.logger.info("CAPTCHA received successfully (status: %s)", response.status)
                    return response_data
                else:
                    self.logger.error("CAPTCHA response missing payload/content: %s", response_data)
                    raise Exception(f"Invalid CAPTCHA response structure")
                    
            except json.JSONDecodeError as e:
                self.logger.error("Failed to parse CAPTCHA JSON: %s", str(e))
                self.logger.error("Response text was: %s", response_text)
                raise Exception(f"CAPTCHA JSON decode error: {str(e)}")
            except Exception as e:
                self.logger.error("CAPTCHA request failed: %s", str(e))
                raise
    
    async def submit_search_form(
        self, 
        search_data: str, 
        captcha_solution: str, 
        captcha_id: str, 
        captcha_token: str
    ) -> Dict[str, Any]:  # Changed return type
        """Submit search form to Apple - FIXED"""
        await self._ensure_session()
        
        headers = {
            **self._get_base_headers(),
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Content-Type": "application/json",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Referer": config.APPLE_FORM_URL,
            "Origin": config.APPLE_BASE_URL,
            "X-Requested-With": "XMLHttpRequest",
        }
        
        cookie_header = self._format_cookies()
        if cookie_header:
            headers["Cookie"] = cookie_header
        
        payload = {
            "id": search_data,
            "captcha": {
                "id": captcha_id,
                "answer": captcha_solution,
                "token": captcha_token,
            }
        }
        
        self.logger.info("Submitting search form with payload: %s", payload)
        self.logger.info("Using cookies: %s", self.cookies)
        
        async with self.session.post(
            config.APPLE_FORM_URL,
            json=payload,
            headers=headers,
            allow_redirects=False
        ) as response:
            self._update_cookies(response)
            
            # Handle redirects
            if response.status in [302, 303, 307] and 'Location' in response.headers:
                location = response.headers['Location']
                redirect_url = config.APPLE_BASE_URL + location
                
                self.logger.info("Following redirect to: %s", redirect_url)
                
                redirect_headers = {
                    **self._get_base_headers(),
                    "Accept": "application/json, text/javascript, */*; q=0.01",
                    "Sec-Fetch-Dest": "empty",
                    "Sec-Fetch-Mode": "cors",
                    "Referer": config.APPLE_FORM_URL,
                    "X-Requested-With": "XMLHttpRequest",
                }
                
                cookie_header = self._format_cookies()
                if cookie_header:
                    redirect_headers["Cookie"] = cookie_header
                
                async with self.session.get(
                    redirect_url, 
                    headers=redirect_headers
                ) as redirect_response:
                    self._update_cookies(redirect_response)
                    
                    # Read response INSIDE context
                    response_text = await redirect_response.text()
                    try:
                        import json
                        return json.loads(response_text)
                    except:
                        return {"raw": response_text, "status": redirect_response.status}
            
            # Non-redirect response
            response_text = await response.text()
            try:
                import json
                return json.loads(response_text)
            except:
                return {"raw": response_text, "status": response.status}
    
    def _format_cookies(self) -> str:
        """Format cookies for Cookie header"""
        if not self.cookies:
            return ""
        return "; ".join([f"{k}={v}" for k, v in self.cookies.items()])
    
    def _update_cookies(self, response):
        """Update cookies from response"""
        if hasattr(response, 'cookies'):
            # aiohttp cookies are SimpleCookie objects
            for key in response.cookies.keys():
                cookie = response.cookies.get(key)
                if cookie:
                    self.cookies[key] = cookie.value
                    self.logger.debug("Updated cookie: %s=%s", key, cookie.value)
    
    def get_cookies(self) -> Dict[str, str]:
        return self.cookies.copy()
    
    def set_cookies(self, cookies: Dict[str, str]):
        self.cookies = cookies.copy()
        self.logger.info("Set cookies: %s", self.cookies)
    
    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()