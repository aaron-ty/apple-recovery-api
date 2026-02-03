import logging
from typing import Optional
from src.core.config import config
from src.domain.entities.captcha_task import CaptchaTask
from src.infrastructure.http.captcha_client import TwoCaptchaClient
from datetime import datetime

class CaptchaService:
    """Domain service for CAPTCHA operations"""
    
    def __init__(self, captcha_client=None):
        self.logger = logging.getLogger(__name__)
        
        # Use provided client or create one based on config
        if captcha_client:
            self.captcha_client = captcha_client
            self.logger.info("Using provided CAPTCHA client")
        elif config.CAPTCHA_API_KEY and config.CAPTCHA_SERVICE_URL:
            self.captcha_client = TwoCaptchaClient()
            self.logger.info("Using 2Captcha service for CAPTCHA solving")
        else:
            self.captcha_client = None
            self.logger.warning("No CAPTCHA service configured")
    
    async def solve_captcha(self, captcha_data: dict) -> CaptchaTask:
        """Solve CAPTCHA using external service or fallback"""
        captcha_task = CaptchaTask(created_at=datetime.now())
        
        base64_str = captcha_data.get('payload', {}).get('content', '')
        if not base64_str:
            raise ValueError("No CAPTCHA image data received")
        
        # Convert base64 to bytes
        import base64
        try:
            image_bytes = base64.b64decode(base64_str)
            self.logger.info("CAPTCHA image decoded: %s bytes", len(image_bytes))
        except Exception as e:
            self.logger.error("Failed to decode CAPTCHA image: %s", e)
            raise
        
        # Use external service if configured
        if self.captcha_client:
            try:
                solution_data = await self.captcha_client.solve_captcha(
                    image_bytes, 
                    config.CAPTCHA_TIMEOUT
                )
                captcha_task.task_id = solution_data.get('task_id')
                captcha_task.solution = solution_data.get('text', '')
                
                if not captcha_task.solution:
                    raise ValueError("Empty CAPTCHA solution received")
                    
            except Exception as e:
                self.logger.error("CAPTCHA service failed: %s", e)
                raise
        else:
            # Fallback: Save image and ask for manual input
            raise ValueError(
                "CAPTCHA service not configured. "
                "Set CAPTCHA_SERVICE_URL and CAPTCHA_API_KEY environment variables."
            )
        
        captcha_task.solved_at = datetime.now()
        self.logger.info("CAPTCHA solved: '%s'", captcha_task.solution)
        return captcha_task
    
    async def report_accuracy(self, task_id: str, correct: bool) -> bool:
        """Report CAPTCHA solution accuracy"""
        if not task_id or not self.captcha_client:
            return False
        
        try:
            return await self.captcha_client.report_accuracy(task_id, correct)
        except Exception as e:
            self.logger.warning("Failed to report CAPTCHA accuracy: %s", e)
            return False