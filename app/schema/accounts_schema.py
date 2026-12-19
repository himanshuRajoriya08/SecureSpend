from pydantic import BaseModel, EmailStr, Field, ValidationError, ConfigDict, field_validator
from typing import Optional
from datetime import datetime


class AccountRegister(BaseModel):
    user_name: str = Field(..., min_length=3, max_length=50)
    email: EmailStr = Field(..., max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    date: Optional[datetime] = None
    otp: int = Field(..., ge=100000, le=999999)

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError("Password must have uppercase")
        if not any(c.islower() for c in v):
            raise ValueError("Password must have lowercase")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must have a digit")
        return v

    model_config = ConfigDict(extra="forbid")


class AccountUpdate(BaseModel):
    user_name: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[EmailStr] = Field(None, max_length=120)
    password: Optional[str] = Field(None, min_length=8, max_length=128)
    date: Optional[datetime] = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if v is None:
            return v
        if not any(c.isupper() for c in v) or not any(c.islower() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain uppercase, lowercase, and numeric characters")
        return v
