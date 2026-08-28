from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

class LabTestRequestCreate(BaseModel):
    treatment_id: Optional[int] = Field(default=None, gt=0)
    test_type_id: int = Field(..., gt=0)
    priority: Optional[str] = Field(default="normal")
    request_notes: Optional[str] = None


class LabTestRequestReject(BaseModel):
    reason: str


class LabTestRequestResultCreate(BaseModel):
    measured_residue_level: Decimal = Field(..., ge=0, le=Decimal("99.999"))
    test_date: Optional[datetime] = None


class LabTestRequestResponse(BaseModel):
    request_id: int
    animal_id: int
    animal: Optional[object] = None
    treatment_id: Optional[int] = None
    test_type: Optional[object] = None
    status: str
    priority: str
    requested_by: Optional[object] = None
    assigned_to: Optional[object] = None
    request_notes: Optional[str] = None
    requested_at: Optional[datetime] = None
    accepted_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    completed_test_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)
