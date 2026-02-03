from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class AppleAccount(BaseModel):
    """Entity representing an Apple account"""
    result: str
    result_code: str
    locked: str
    auth: str
    paid: str
    multi_email: str
    not_active: str
    phone: Optional[str] = None
    email: Optional[str] = None
    timestamp: int
    
    @classmethod
    def create_from_data(cls, data: dict) -> "AppleAccount":
        return cls(
            result=data.get("result", ""),
            result_code=data.get("result_code", ""),
            locked=data.get("locked", "Нет"),
            auth=data.get("auth", "Только пароль"),
            paid=data.get("paid", "Нет"),
            multi_email=data.get("multi_email", "Нет"),
            not_active=data.get("not_active", "Нет"),
            phone=data.get("phone"),
            email=data.get("email"),
            timestamp=int(datetime.now().timestamp())
        )

class AppleSearchResponse(BaseModel):
    """Legacy response format compatibility"""
    status: str
    code: int
    message: str
    records: List[AppleAccount]
    timestamp: int