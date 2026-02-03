from pydantic import BaseModel, field_validator
import re

class Phone(BaseModel):
    """Value Object for phone validation"""
    value: str
    
    @field_validator('value')
    @classmethod
    def validate_phone(cls, v):
        if not v:
            raise ValueError("Phone cannot be empty")
        
        # Clean the phone number
        cleaned = re.sub(r'[^\d+]', '', v)
        
        # Russian phone number validation
        if cleaned.startswith('8'):
            cleaned = '+7' + cleaned[1:]
        elif cleaned.startswith('7'):
            cleaned = '+' + cleaned
        
        if not re.match(r'^\+7\d{10}$', cleaned):
            raise ValueError("Invalid phone number format")
        
        return cleaned
    
    def __str__(self):
        return self.value