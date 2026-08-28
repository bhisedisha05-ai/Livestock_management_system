from typing import Annotated, Optional
from decimal import Decimal
from pydantic import BaseModel, Field
from datetime import datetime


class TreatmentCreate(BaseModel):
    medicine_id: int
    dosage: str = Field(..., min_length=1, max_length=100)
    treatment_date: Optional[datetime] = None
    notes: Optional[str] = None


class TreatmentUpdate(BaseModel):
    medicine_id: Optional[int] = None
    dosage: Optional[str] = Field(None, min_length=1, max_length=100)
    treatment_date: Optional[datetime] = None
    notes: Optional[str] = None


class MedicineInfo(BaseModel):
    medicine_id: int
    medicine_name: str
    mrl_limit_mg_kg: Annotated[Decimal, Field(ge=Decimal("0"), le=Decimal("99.999"), decimal_places=3)]


class UserInfo(BaseModel):
    user_id: int
    name: Optional[str] = None


class TreatmentResponse(BaseModel):
    treatment_id: int
    animal_id: int
    medicine: MedicineInfo
    dosage: str
    treatment_date: datetime
    withdrawal_end_date: datetime
    given_by: UserInfo
    notes: Optional[str] = None


class WithdrawalStatusResponse(BaseModel):
    status: str
    withdrawal_end_date: Optional[datetime] = None
    remaining_seconds: Optional[int] = None
    remaining_days: Optional[float] = None
