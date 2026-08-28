from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional


class LabTestTypeCreate(BaseModel):
    name: str = Field(..., min_length=1)
    description: Optional[str] = None
    unit: Optional[str] = None


class LabTestTypeUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    unit: Optional[str] = None
    is_active: Optional[bool] = None


class LabTestTypeResponse(BaseModel):
    test_type_id: int
    name: str
    description: Optional[str]
    unit: Optional[str]
    is_active: bool
    created_by_user_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
