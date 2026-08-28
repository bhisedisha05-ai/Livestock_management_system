from typing import Optional, Any, List
from decimal import Decimal
from pydantic import BaseModel, Field, validator


class MedicineCreate(BaseModel):
    medicine_name: str = Field(..., min_length=1, max_length=100)
    withdrawal_days_milk: Optional[int] = Field(0, ge=0)
    withdrawal_days_eggs: Optional[int] = Field(0, ge=0)
    withdrawal_days_meat: Optional[int] = Field(0, ge=0)
    mrl_limit_mg_kg: Decimal = Field(...)
    description: Optional[Any] = None

    @validator("medicine_name")
    def name_strip(cls, v):
        return v.strip()


class MedicineUpdate(BaseModel):
    medicine_name: Optional[str]
    withdrawal_days_milk: Optional[int] = Field(None, ge=0)
    withdrawal_days_eggs: Optional[int] = Field(None, ge=0)
    withdrawal_days_meat: Optional[int] = Field(None, ge=0)
    mrl_limit_mg_kg: Optional[Decimal]
    description: Optional[Any]

    @validator("medicine_name")
    def name_strip(cls, v):
        if v is None:
            return v
        return v.strip()


class MedicineResponse(BaseModel):
    medicine_id: int
    medicine_name: str
    withdrawal_days_milk: int
    withdrawal_days_eggs: int
    withdrawal_days_meat: int
    mrl_limit_mg_kg: Decimal
    description: Optional[Any]

    class Config:
        from_attributes = True


class BulkUploadResult(BaseModel):
    created: int
    failed: int
    failures: Optional[List[str]] = None

    class Config:
        from_attributes = True
