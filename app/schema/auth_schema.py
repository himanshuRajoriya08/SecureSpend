from pydantic import BaseModel, EmailStr, Field, ValidationError, ConfigDict, field_validator

class VerifyingEmail(BaseModel):
    email : EmailStr
    model_config = ConfigDict(extra="forbid")

class LoginSchema(BaseModel):
    email: EmailStr
    password: str
    model_config = ConfigDict(extra="forbid")

class ResetPassword(BaseModel):
    token: str = Field(..., min_length=32, max_length=128)
    password: str = Field(..., min_length=8, max_length=128)
    model_config = ConfigDict(extra="forbid")

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if not any(c.isupper() for c in v) or not any(c.islower() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain uppercase, lowercase, and numeric characters")
        return v
