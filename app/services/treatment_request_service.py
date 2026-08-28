from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.animals import Animal
from app.models.user import User
from app.models.medicines import Medicine
from app.models.treatment_requests import TreatmentRequest

from app.schemas.treatment_request import (
    TreatmentRequestCreate,
    TreatmentRequestStatusUpdate,
    TreatmentFromRequestCreate,
    TreatmentRequestOut,
)
from app.schemas.treatments import TreatmentResponse

# --- Reuse existing treatment creation logic -------------------------------
# ASSUMPTION: your project already has a service that creates a TreatmentLog
# row (used by whatever endpoint currently creates treatments directly).
# Import it here instead of duplicating the insert logic. Update this import
# path/function name/schema name to match your actual module if different.
from app.schemas.treatments import TreatmentCreate
from app.models.treatment_logs import TreatmentLog
# -----------------------------------------------------------------------------


ROLE_FARMER = "farmer"
ROLE_VET = "veterinarian"


def _serialize_user(user: User | None):
    if not user:
        return None
    role_name = user.role.role_name if getattr(user, "role", None) else None
    return {
        "user_id": user.user_id,
        "name": user.name,
        "email": user.email,
        "phone_number": user.phone_number,
        "role_name": role_name,
        "farm_name": user.farm_name,
        "created_at": user.created_at,
    }


def _serialize_treatment_request(request: TreatmentRequest) -> TreatmentRequestOut:
    return TreatmentRequestOut(
        request_id=request.request_id,
        animal_id=request.animal_id,
        requested_by_user_id=request.requested_by_user_id,
        veterinarian_id=request.veterinarian_id,
        medicine_id=request.medicine_id,
        reason=request.reason,
        status=request.status,
        response_notes=request.response_notes,
        treatment_id=request.treatment_id,
        requested_at=request.requested_at,
        responded_at=request.responded_at,
        animal=request.animal,
        veterinarian=_serialize_user(request.veterinarian),
        medicine=request.medicine,
    )


def _determine_withdrawal_type(animal: Animal) -> str:
    """Determine withdrawal product type based on animal breed."""
    cat = None
    if getattr(animal, "breed", None) and getattr(animal.breed, "animal_category", None):
        cat = animal.breed.animal_category.lower()
    if not cat:
        cat = ""

    if any(k in cat for k in ("poultry", "chicken", "hen", "duck")):
        return "eggs"
    if any(k in cat for k in ("dairy", "cow", "buffalo", "goat", "sheep")):
        return "milk"
    return "meat"


def _compute_withdrawal_end(treatment_date: datetime, medicine: Medicine, animal: Animal) -> datetime:
    """Calculate withdrawal end date based on animal type and medicine."""
    wtype = _determine_withdrawal_type(animal)
    field = f"withdrawal_days_{wtype}"
    days = getattr(medicine, field, 0) or 0
    return treatment_date + timedelta(days=int(days))


def _require_role(current_user: User, role_name: str):
    current_role = (current_user.role.role_name if current_user.role else "").strip().lower()
    if current_role != role_name.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Only a {role_name} can perform this action."
        )


def create_treatment_request(
    db: Session, data: TreatmentRequestCreate, current_user: User
) -> TreatmentRequest:
    _require_role(current_user, ROLE_FARMER)

    animal = db.query(Animal).filter(Animal.animal_id == data.animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found.")
    if animal.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only request treatment for your own animals."
        )

    vet = db.query(User).filter(User.user_id == data.veterinarian_id).first()
    if not vet or (vet.role and vet.role.role_name.lower() != ROLE_VET):
        raise HTTPException(status_code=404, detail="Veterinarian not found.")

    if data.medicine_id is not None:
        medicine = db.query(Medicine).filter(Medicine.medicine_id == data.medicine_id).first()
        if not medicine:
            raise HTTPException(status_code=404, detail="Medicine not found.")

    existing_pending = (
        db.query(TreatmentRequest)
        .filter(
            TreatmentRequest.animal_id == data.animal_id,
            TreatmentRequest.requested_by_user_id == current_user.user_id,
            TreatmentRequest.veterinarian_id == data.veterinarian_id,
            TreatmentRequest.status.in_(["pending", "accepted"]),
        )
        .first()
    )
    if existing_pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A treatment request for this animal and veterinarian is already pending or accepted.",
        )

    if animal.status == "healthy":
        animal.status = "sick"
        db.add(animal)

    treatment_request = TreatmentRequest(
        animal_id=data.animal_id,
        requested_by_user_id=current_user.user_id,
        veterinarian_id=data.veterinarian_id,
        medicine_id=data.medicine_id,
        reason=data.reason,
        status="pending",
    )
    db.add(treatment_request)
    db.commit()
    db.refresh(treatment_request)
    return _serialize_treatment_request(treatment_request)


def get_all_treatment_requests(db: Session, current_user: User):
    role_name = (current_user.role.role_name if current_user.role else "").strip().lower()

    if role_name not in (ROLE_FARMER, ROLE_VET):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only farmers or veterinarians can view treatment requests."
        )

    rows = db.query(TreatmentRequest).order_by(TreatmentRequest.requested_at.desc()).all()
    return [_serialize_treatment_request(row) for row in rows]


def get_my_treatment_requests(db: Session, current_user: User):
    role_name = (current_user.role.role_name if current_user.role else "").strip().lower()

    if role_name == ROLE_FARMER:
        query = db.query(TreatmentRequest).filter(
            TreatmentRequest.requested_by_user_id == current_user.user_id
        )
    elif role_name == ROLE_VET:
        query = db.query(TreatmentRequest).filter(
            TreatmentRequest.veterinarian_id == current_user.user_id
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only farmers or veterinarians can view treatment requests."
        )

    rows = query.order_by(TreatmentRequest.requested_at.desc()).all()
    return [_serialize_treatment_request(row) for row in rows]


def _get_authorized_request(
    db: Session, request_id: int, current_user: User
) -> TreatmentRequest:
    treatment_request = db.query(TreatmentRequest).filter(
        TreatmentRequest.request_id == request_id
    ).first()
    if not treatment_request:
        raise HTTPException(status_code=404, detail="Treatment request not found.")

    is_owner_farmer = treatment_request.requested_by_user_id == current_user.user_id
    is_assigned_vet = treatment_request.veterinarian_id == current_user.user_id

    if not (is_owner_farmer or is_assigned_vet):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this treatment request."
        )
    return treatment_request


def get_treatment_request_by_id(
    db: Session, request_id: int, current_user: User
) -> TreatmentRequestOut:
    request = _get_authorized_request(db, request_id, current_user)
    return _serialize_treatment_request(request)


def update_treatment_request_status(
    db: Session,
    request_id: int,
    data: TreatmentRequestStatusUpdate,
    current_user: User,
) -> TreatmentRequest:
    _require_role(current_user, ROLE_VET)

    treatment_request = db.query(TreatmentRequest).filter(
        TreatmentRequest.request_id == request_id
    ).first()
    if not treatment_request:
        raise HTTPException(status_code=404, detail="Treatment request not found.")

    if treatment_request.veterinarian_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This request is not assigned to you."
        )

    if treatment_request.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Request is already '{treatment_request.status}' and cannot be updated."
        )

    if data.status not in {"accepted", "rejected"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be either 'accepted' or 'rejected'.",
        )

    treatment_request.status = data.status
    treatment_request.response_notes = data.response_notes
    treatment_request.responded_at = datetime.utcnow()

    if data.status == "accepted":
        animal = db.query(Animal).filter(Animal.animal_id == treatment_request.animal_id).first()
        if animal:
            animal.status = "under_treatment"
            db.add(animal)

    db.commit()
    db.refresh(treatment_request)
    return _serialize_treatment_request(treatment_request)


def create_treatment_from_request(
    db: Session,
    request_id: int,
    data: TreatmentFromRequestCreate,
    current_user: User,
):
    _require_role(current_user, ROLE_VET)

    treatment_request = db.query(TreatmentRequest).filter(
        TreatmentRequest.request_id == request_id
    ).first()
    if not treatment_request:
        raise HTTPException(status_code=404, detail="Treatment request not found.")

    if treatment_request.veterinarian_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This request is not assigned to you."
        )

    if treatment_request.status != "accepted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only an accepted request can be turned into a treatment."
        )

    if treatment_request.treatment_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A treatment has already been created for this request.",
        )

    medicine_id = data.medicine_id or treatment_request.medicine_id
    if medicine_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A medicine_id must be provided (none was set on the original request)."
        )

    # Fetch medicine and animal
    medicine = db.query(Medicine).filter(Medicine.medicine_id == medicine_id).first()
    if not medicine:
        raise HTTPException(status_code=404, detail="Medicine not found.")

    animal = db.query(Animal).filter(Animal.animal_id == treatment_request.animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found.")

    # Set treatment date
    treatment_date = data.treatment_date or datetime.utcnow()

    # Calculate withdrawal end date
    withdrawal_end_date = _compute_withdrawal_end(treatment_date, medicine, animal)

    # Create treatment log directly
    treatment_log = TreatmentLog(
        animal_id=treatment_request.animal_id,
        medicine_id=medicine_id,
        dosage=data.dosage,
        treatment_date=treatment_date,
        withdrawal_end_date=withdrawal_end_date,
        given_by_user_id=current_user.user_id,
        notes=data.notes,
    )
    db.add(treatment_log)
    db.commit()
    db.refresh(treatment_log)

    treatment_request.treatment_id = treatment_log.treatment_id
    treatment_request.status = "completed"
    db.commit()
    db.refresh(treatment_request)
    db.refresh(treatment_log)

    return TreatmentResponse(
        treatment_id=treatment_log.treatment_id,
        animal_id=treatment_log.animal_id,
        medicine={
            "medicine_id": medicine.medicine_id,
            "medicine_name": medicine.medicine_name,
            "mrl_limit_mg_kg": medicine.mrl_limit_mg_kg,
        },
        dosage=treatment_log.dosage,
        treatment_date=treatment_log.treatment_date,
        withdrawal_end_date=treatment_log.withdrawal_end_date,
        given_by={"user_id": current_user.user_id, "name": current_user.name},
        notes=treatment_log.notes,
    )
