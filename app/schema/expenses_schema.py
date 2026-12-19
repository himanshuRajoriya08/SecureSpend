from pydantic import BaseModel, ValidationError, ConfigDict, Field, field_validator, model_validator
from typing import Optional
from datetime import datetime
from decimal import Decimal


def _trim_non_blank(value):
    if isinstance(value, str):
        value = value.strip()
        if not value:
            raise ValueError("This field must not be blank")
    return value


class ExpenseCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    earning: Optional[Decimal] = Field(None, gt=0, max_digits=12, decimal_places=2)
    spending: Optional[Decimal] = Field(None, gt=0, max_digits=12, decimal_places=2)
    description: str = Field(..., min_length=1, max_length=500)
    date: Optional[datetime] = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "description", mode="before")
    @classmethod
    def trim_text(cls, value):
        return _trim_non_blank(value)

    @model_validator(mode="after")
    def validate_amount(self):
        if self.earning is None and self.spending is None:
            raise ValueError("Either earning or spending must be provided")
        if self.earning is not None and self.spending is not None:
            raise ValueError("Provide either earning or spending, not both")
        return self

class ExpenseUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    earning: Optional[Decimal] = Field(None, gt=0, max_digits=12, decimal_places=2)
    spending: Optional[Decimal] = Field(None, gt=0, max_digits=12, decimal_places=2)
    description: Optional[str] = Field(None, min_length=1, max_length=500)
    date: Optional[datetime] = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "description", mode="before")
    @classmethod
    def trim_text(cls, value):
        return _trim_non_blank(value)

    @model_validator(mode="after")
    def validate_amounts(self):
        if self.earning is not None and self.spending is not None:
            raise ValueError("Provide either earning or spending, not both")
        return self
