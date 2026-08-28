from datetime import datetime
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.lab_test_requests import LabTestRequest
from app.models.lab_test_types import LabTestType
from app.models.animals import Animal
from app.models.treatment_logs import TreatmentLog
from app.models.user import User
from app.models.lab_tests import LabTest

from app.services.lab_test_service import (
    get_treatment_for_animal,
    create_lab_test,
)


LAB_TECH_ROLE_NAMES = {"lab technician", "laboratory technician", "lab_technician", "lab"}


def _is_lab_technician(user: User) -> bool:
    try:
        rn = (user.role.role_name or "").strip().lower()
    except Exception:
        rn = ""
    return rn in LAB_TECH_ROLE_NAMES or rn == "admin"


def _is_veterinarian(user: User) -> bool:
    try:
        rn = (user.role.role_name or "").strip().lower()
    except Exception:
        rn = ""
    return rn == "veterinarian" or rn == "admin"


def create_lab_test_request(db: Session, animal_id: int, payload, current_user: User) -> LabTestRequest:
    if not _is_veterinarian(current_user):
        raise HTTPException(status_code=403, detail="Only veterinarians can create lab test requests")

    animal = db.query(Animal).filter(Animal.animal_id == animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")

    if animal.user_id != current_user.user_id and not current_user.role.role_name.lower() == "admin":
        raise HTTPException(status_code=403, detail="You do not have access to this animal")

    test_type = db.query(LabTestType).filter(LabTestType.test_type_id == payload.test_type_id, LabTestType.is_active == True).first()
    if not test_type:
        raise HTTPException(status_code=404, detail="Test type not found or inactive")

    if payload.treatment_id is not None:
        treatment = db.query(TreatmentLog).filter(TreatmentLog.treatment_id == payload.treatment_id).first()
        if not treatment:
            raise HTTPException(status_code=404, detail="Treatment not found")
        if treatment.animal_id != animal.animal_id:
            raise HTTPException(status_code=400, detail="Treatment does not belong to this animal")

    req = LabTestRequest(
        animal_id=animal.animal_id,
        treatment_id=payload.treatment_id,
        test_type_id=payload.test_type_id,
        requested_by_user_id=current_user.user_id,
        assigned_to_user_id=None,
        status="pending",
        priority=payload.priority or "normal",
        request_notes=payload.request_notes,
    )

    db.add(req)
    try:
        db.commit()
        db.refresh(req)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to create lab test request")

    return req


def list_lab_test_requests(db: Session, current_user: User, status: Optional[str] = None, priority: Optional[str] = None):
    if not _is_lab_technician(current_user) and not current_user.role.role_name.lower() == "admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    q = db.query(LabTestRequest).join(Animal, LabTestRequest.animal_id == Animal.animal_id)
    if status:
        q = q.filter(LabTestRequest.status == status)
    if priority:
        q = q.filter(LabTestRequest.priority == priority)

    # eager load useful relationships
    rows = q.order_by(LabTestRequest.requested_at.desc()).all()
    return rows


def get_lab_test_request(db: Session, request_id: int, current_user: User) -> LabTestRequest:
    req = db.query(LabTestRequest).filter(LabTestRequest.request_id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Lab test request not found")

    # Access: requesting vet, assigned lab tech, or admin
    is_requesting_vet = req.requested_by_user_id == current_user.user_id
    is_assigned = req.assigned_to_user_id == current_user.user_id
    is_admin = (current_user.role.role_name or "").strip().lower() == "admin"

    if not (is_requesting_vet or is_assigned or _is_lab_technician(current_user) or is_admin):
        raise HTTPException(status_code=403, detail="Forbidden")

    return req


def accept_lab_test_request(db: Session, request_id: int, current_user: User) -> LabTestRequest:
    if not _is_lab_technician(current_user):
        raise HTTPException(status_code=403, detail="Only lab technicians can accept requests")

    req = db.query(LabTestRequest).filter(LabTestRequest.request_id == request_id).with_for_update().first()
    if not req:
        raise HTTPException(status_code=404, detail="Lab test request not found")

    if req.status != "pending":
        raise HTTPException(status_code=409, detail="Only pending requests can be accepted")

    req.status = "accepted"
    req.assigned_to_user_id = current_user.user_id
    req.accepted_at = datetime.utcnow()

    try:
        db.commit()
        db.refresh(req)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to accept request")

    return req


def start_lab_test_request(db: Session, request_id: int, current_user: User) -> LabTestRequest:
    if not _is_lab_technician(current_user):
        raise HTTPException(status_code=403, detail="Only lab technicians can start requests")

    req = db.query(LabTestRequest).filter(LabTestRequest.request_id == request_id).with_for_update().first()
    if not req:
        raise HTTPException(status_code=404, detail="Lab test request not found")

    if req.assigned_to_user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="You are not assigned to this request")

    if req.status != "accepted":
        raise HTTPException(status_code=400, detail="Only accepted requests can be started")

    req.status = "in_progress"
    try:
        db.commit()
        db.refresh(req)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to start request")

    return req


def complete_lab_test_request(db: Session, request_id: int, payload, current_user: User):
    if not _is_lab_technician(current_user):
        raise HTTPException(status_code=403, detail="Only lab technicians can complete requests")

    req = db.query(LabTestRequest).filter(LabTestRequest.request_id == request_id).with_for_update().first()
    if not req:
        raise HTTPException(status_code=404, detail="Lab test request not found")

    if req.assigned_to_user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="You are not assigned to this request")

    if req.status not in ("accepted", "in_progress"):
        raise HTTPException(status_code=400, detail="Request must be accepted or in_progress to complete")

    animal = db.query(Animal).filter(Animal.animal_id == req.animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")

    if req.treatment_id is not None:
        # validate treatment belongs to animal
        treatment = db.query(TreatmentLog).filter(TreatmentLog.treatment_id == req.treatment_id).first()
        if not treatment or treatment.animal_id != animal.animal_id:
            raise HTTPException(status_code=400, detail="Invalid treatment for this animal")

    test_type = db.query(LabTestType).filter(LabTestType.test_type_id == req.test_type_id, LabTestType.is_active == True).first()
    if not test_type:
        raise HTTPException(status_code=404, detail="Test type not found or inactive")

    # Create the LabTest using existing service. Pass test_type_id so the LabTest is linked.
    try:
        lab_test, treatment, medicine = create_lab_test(
            db=db,
            animal=animal,
            treatment_id=req.treatment_id,
            measured_residue_level=payload.measured_residue_level,
            test_date=payload.test_date,
            test_type_id=req.test_type_id,
            current_user=current_user,
        )
    except HTTPException:
        raise

    # Link request and update status atomically
    req.status = "completed"
    req.completed_at = datetime.utcnow()
    req.completed_test_id = lab_test.test_id

    try:
        db.commit()
        db.refresh(req)
        db.refresh(lab_test)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to finalize lab test request completion")

    return req, lab_test


def reject_lab_test_request(db: Session, request_id: int, reason: str, current_user: User) -> LabTestRequest:
    if not _is_lab_technician(current_user):
        raise HTTPException(status_code=403, detail="Only lab technicians can reject requests")

    req = db.query(LabTestRequest).filter(LabTestRequest.request_id == request_id).with_for_update().first()
    if not req:
        raise HTTPException(status_code=404, detail="Lab test request not found")

    if req.status not in ("pending", "accepted", "in_progress"):
        raise HTTPException(status_code=400, detail="Cannot reject a request in its current state")

    req.status = "rejected"
    req.rejection_reason = reason
    req.rejected_at = datetime.utcnow()

    try:
        db.commit()
        db.refresh(req)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to reject request")

    return req
