from pydantic_settings import BaseSettings
from typing import Optional

class AppConfig(BaseSettings):
    """Application configuration"""
    MODE: str = "dev"
    DEBUG: Optional[bool] = None
    SERVICE_NAME: str = "apple-recovery"
    VERSION_NO: str="v1.0.0"
    VERSION_NO_VALUE: str="v1"
    BASE_URL: str="http://localhost:8000"
    
    # Apple service URLs
    APPLE_BASE_URL: str = "https://iforgot.apple.com"
    APPLE_FORM_URL: str = "https://iforgot.apple.com/password/verify/appleid"
    APPLE_CAPTCHA_URL: str = "https://iforgot.apple.com/captcha"
    
    # Captcha service
    CAPTCHA_SERVICE_URL: Optional[str] = None
    CAPTCHA_PROVIDER: Optional[str] = None
    CAPTCHA_API_KEY: Optional[str] = None 
    CAPTCHA_TIMEOUT: int = 5
    
    # Timeouts
    TASK_TIMEOUT: int = 60
    CAPTCHA_SOLUTION_LIFETIME: int = 180  # 3 minutes
    
    # Validator service
    VALIDATOR_URL: Optional[str] = "http://validator-service/api/vl/validate"  # Default URL
    
    class Config:
        case_sensitive = True
import os      
def get_settings() -> AppConfig:
    # Load MODE from the environment first (if available)
    mode = os.getenv("MODE", "dev") # check mode in .env
    env_file = f".env.{mode}"
    return AppConfig(_env_file=env_file)


config = get_settings()
