
from typing import Dict, Any, Optional
from src.domain.entities.captcha_task import CaptchaTask

class SessionRepository:
    """Repository for managing session data (in-memory)"""
    
    def __init__(self):
        self._current_session: Optional[Dict[str, Any]] = None
    
    def get_session(self) -> Optional[Dict[str, Any]]:
        """Get current session data"""
        return self._current_session
    
    def save_session(self, session_data: Dict[str, Any]):
        """Save session data"""
        self._current_session = session_data
    
    def clear_session(self):
        """Clear current session"""
        self._current_session = None