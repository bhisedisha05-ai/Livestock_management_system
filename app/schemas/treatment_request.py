from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.animals import AnimalResponse
from app.schemas.auth import UserOut
from app.schemas.medicines import MedicineResponse


# ---------- Create (Farmer) ----------

class TreatmentRequestCreate(BaseModel):
    animal_id: int
    veterinarian_id: int
    medicine_id: Optional[int] = None
    reason: Optional[str] = Field(None, max_length=2000)


# ---------- Status update (Veterinarian: accept / reject) ----------

class TreatmentRequestStatusUpdate(BaseModel):
    status: Literal["accepted", "rejected"]
    response_notes: Optional[str] = Field(None, max_length=2000)


# ---------- Create actual treatment from an accepted request (Veterinarian) ----------
# NOTE: This intentionally mirrors the fields of the existing
# TreatmentLogCreate schema (see services/treatment_log_service.py /
# schemas/treatment_log.py in the current codebase), minus the fields that
# are already known from the treatment request itself (animal_id,
# medicine_id default, given_by_user_id). Adjust field names here if your
# existing TreatmentLogCreate schema differs.

class TreatmentFromRequestCreate(BaseModel):
    medicine_id: Optional[int] = None  # overrides the request's medicine_id if provided
    dosage: str = Field(..., max_length=50)
    treatment_date: Optional[datetime] = None  # defaults to now if not provided
    notes: Optional[str] = None


# ---------- Read ----------

class TreatmentRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    request_id: int
    animal_id: int
    requested_by_user_id: int
    veterinarian_id: int
    medicine_id: Optional[int] = None
    reason: Optional[str] = None
    status: str
    response_notes: Optional[str] = None
    treatment_id: Optional[int] = None
    requested_at: Optional[datetime] = None
    responded_at: Optional[datetime] = None
    animal: Optional[AnimalResponse] = None
    veterinarian: Optional[UserOut] = None
    medicine: Optional[MedicineResponse] = None
