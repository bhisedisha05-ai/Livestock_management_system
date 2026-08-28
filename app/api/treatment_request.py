from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

# ASSUMPTION: adjust these two imports to match your actual project layout.
# `get_db` = your existing DB session dependency (e.g. from database.py)
# `get_current_user` = your existing auth dependency that decodes the JWT /
# session and returns the current `User` row (e.g. from auth/dependencies.py)
from app.db.session import get_db
from app.utils.dependecies import get_current_user

from app.models.user import User
from app.models.treatment_logs import TreatmentLog
from app.schemas.treatment_request import (
    TreatmentRequestCreate,
    TreatmentRequestStatusUpdate,
    TreatmentFromRequestCreate,
    TreatmentRequestOut,
)
from app.schemas.treatments import TreatmentResponse
from app.services import treatment_request_service


router = APIRouter(prefix="/treatment-requests", tags=["Treatment Requests"])


@router.post("", response_model=TreatmentRequestOut, status_code=201)
def create_treatment_request(
    data: TreatmentRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Farmer: request a veterinarian to treat one of their animals."""
    return treatment_request_service.create_treatment_request(db, data, current_user)


@router.get("", response_model=List[TreatmentRequestOut])
def get_treatment_request(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all treatment requests."""
    return treatment_request_service.get_all_treatment_requests(db, current_user)


@router.get("/my", response_model=List[TreatmentRequestOut])
def list_my_treatment_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Farmer: all requests they raised.
    Veterinarian: all requests assigned to them.
    """
    return treatment_request_service.get_my_treatment_requests(db, current_user)


@router.get("/{request_id}", response_model=TreatmentRequestOut)
def get_treatment_request_by_id_route(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Owning farmer or assigned veterinarian only."""
    return treatment_request_service.get_treatment_request_by_id(
        db, request_id, current_user
    )


@router.patch("/{request_id}/status", response_model=TreatmentRequestOut)
def update_treatment_request_status(
    request_id: int,
    data: TreatmentRequestStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Veterinarian: accept or reject an assigned, pending request."""
    return treatment_request_service.update_treatment_request_status(
        db, request_id, data, current_user
    )


@router.post("/{request_id}/treatment", response_model=TreatmentResponse, status_code=201)
def create_treatment_from_request(
    request_id: int,
    data: TreatmentFromRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Veterinarian: create the actual treatment log from an accepted request."""
    return treatment_request_service.create_treatment_from_request(
        db, request_id, data, current_user
    )
