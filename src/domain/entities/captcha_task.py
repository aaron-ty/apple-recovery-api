from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CaptchaTask(BaseModel):
    """Entity representing a CAPTCHA solving task"""
    task_id: Optional[str] = None
    solution: Optional[str] = None
    image_data: Optional[bytes] = None
    created_at: datetime
    solved_at: Optional[datetime] = None
    
    def is_expired(self, lifetime_seconds: int) -> bool:
        if not self.solved_at:
            return False
        return (datetime.now() - self.solved_at).total_seconds() > lifetime_seconds