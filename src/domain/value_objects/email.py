from pydantic import BaseModel, EmailStr, field_validator

class Email(BaseModel):
    """Value Object for email validation"""
    value: EmailStr
    
    @field_validator('value')
    @classmethod
    def validate_email(cls, v):
        if not v:
            raise ValueError("Email cannot be empty")
        return v.lower().strip()
    
    def __str__(self):
        return self.value