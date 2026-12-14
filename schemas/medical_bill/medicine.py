
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MedicineCreateSchema(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    hsn_code: Optional[str] = Field(default=None, max_length=50)
    unit: Optional[str] = Field(default=None, max_length=50)

    sale_rate: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    gst_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    cess_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)

    description: Optional[str] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Medicine name cannot be empty")
        return value

    @field_validator("hsn_code", "unit", "description")
    @classmethod
    def clean_optional_fields(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value


class MedicineResponseSchema(BaseModel):
    id: int
    name: str
    hsn_code: Optional[str] = None
    unit: Optional[str] = None

    sale_rate: Decimal
    gst_rate: Decimal
    cess_rate: Decimal

    description: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)



# ==================================
# Update Medicine Schema
# ==================================

class MedicineUpdateSchema(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    hsn_code: Optional[str] = Field(default=None, max_length=50)
    unit: Optional[str] = Field(default=None, max_length=50)

    sale_rate: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    gst_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    cess_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)

    description: Optional[str] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Medicine name cannot be empty")
        return value

    @field_validator("hsn_code", "unit", "description")
    @classmethod
    def clean_optional_fields(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value



# ==================================
# Update Medicine Status Schema
# ==================================

class MedicineStatusUpdateSchema(BaseModel):
    is_active: bool
