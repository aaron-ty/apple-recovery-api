import aiohttp
import asyncio
import logging
import base64
from typing import Dict, Any
from src.core.config import config

class TwoCaptchaClient:
    """2Captcha.com API v2 integration for Normal (Image) CAPTCHA"""
    
    BASE_URL = config.CAPTCHA_SERVICE_URL
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        if not config.CAPTCHA_API_KEY:
            raise ValueError("CAPTCHA_API_KEY not configured for 2captcha")
    
    async def solve_captcha(self, image_data: bytes, timeout: int = 60) -> Dict[str, Any]:
        """Solve Normal (Image) CAPTCHA using 2captcha.com API v2"""
        
        # Step 1: Create task
        task_id = await self._create_task(image_data)
        
        # Step 2: Poll for result
        solution = await self._get_task_result(task_id, timeout)
        
        return {
            "task_id": str(task_id),
            "text": solution,
            "time": timeout  # Approximate
        }
    
    async def _create_task(self, image_data: bytes) -> int:
        """Create CAPTCHA solving task"""
        url = f"{self.BASE_URL}/createTask"
        
        # Encode image to base64
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        # Request payload for Normal CAPTCHA (Image-based)
        payload = {
            "clientKey": config.CAPTCHA_API_KEY,
            "task": {
                "type": "ImageToTextTask",
                "body": base64_image,
                "phrase": False,  # Single word
                "case": False,    # Case insensitive
                "numeric": 0,     # Text and numbers
                "math": False,    # No math
                "minLength": 4,   # Typical CAPTCHA length
                "maxLength": 6
            }
        }
        
        self.logger.info("Submitting CAPTCHA to 2captcha (createTask)...")
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as response:
                result = await response.json()
                
                if result.get("errorId") != 0:
                    error_code = result.get("errorCode", "Unknown")
                    error_desc = result.get("errorDescription", "Unknown error")
                    raise Exception(f"2captcha createTask failed: [{error_code}] {error_desc}")
                
                task_id = result.get("taskId")
                if not task_id:
                    raise Exception("No taskId received from 2captcha")
                
                self.logger.info("CAPTCHA task created, taskId: %s", task_id)
                return task_id
    
    async def _get_task_result(self, task_id: int, timeout: int) -> str:
        """Poll for CAPTCHA result"""
        url = f"{self.BASE_URL}/getTaskResult"
        
        payload = {
            "clientKey": config.CAPTCHA_API_KEY,
            "taskId": task_id
        }
        
        self.logger.info("Waiting for CAPTCHA solution (taskId: %s)...", task_id)
        
        # Poll every 5 seconds
        max_attempts = timeout // 5
        
        async with aiohttp.ClientSession() as session:
            for attempt in range(max_attempts):
                # Wait before checking (2captcha recommends 5 seconds minimum)
                await asyncio.sleep(5 if attempt > 0 else 1)
                
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    
                    error_id = result.get("errorId", 0)
                    status = result.get("status", "")
                    
                    # Check for errors
                    if error_id != 0:
                        error_code = result.get("errorCode", "Unknown")
                        error_desc = result.get("errorDescription", "Unknown error")
                        raise Exception(f"2captcha error: [{error_code}] {error_desc}")
                    
                    # Check if ready
                    if status == "ready":
                        solution_data = result.get("solution", {})
                        solution = solution_data.get("text", "")
                        
                        if not solution:
                            raise Exception("Empty CAPTCHA solution received")
                        
                        cost = result.get("cost", "unknown")
                        self.logger.info("CAPTCHA solved: '%s' (cost: $%s)", solution, cost)
                        return solution
                    
                    # Still processing
                    if status == "processing":
                        self.logger.debug("CAPTCHA not ready, attempt %s/%s", attempt + 1, max_attempts)
                        continue
                    
                    # Unknown status
                    self.logger.warning("Unknown status: %s", status)
            
            raise Exception(f"CAPTCHA solving timeout after {timeout} seconds")
    
    async def report_accuracy(self, task_id: str, correct: bool) -> bool:
        """Report correct/incorrect CAPTCHA to 2captcha"""
        method = "reportCorrect" if correct else "reportIncorrect"
        url = f"{self.BASE_URL}/{method}"
        
        payload = {
            "clientKey": config.CAPTCHA_API_KEY,
            "taskId": int(task_id)
        }
        
        self.logger.info("Reporting CAPTCHA accuracy: taskId=%s, correct=%s", task_id, correct)
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    result = await response.json()
                    success = result.get("errorId") == 0
                    
                    if not success:
                        error_code = result.get("errorCode", "Unknown")
                        self.logger.warning("Failed to report CAPTCHA: %s", error_code)
                    
                    return success
        except Exception as e:
            self.logger.warning("Error reporting CAPTCHA accuracy: %s", str(e))
            return False