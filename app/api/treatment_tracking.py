from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta

from app.db.session import get_db
from app.models.treatment_logs import TreatmentLog
from app.models.medicines import Medicine
from app.models.animals import Animal
from app.models.user import User
from app.schemas.treatments import (
    TreatmentCreate,
    TreatmentUpdate,
    TreatmentResponse,
    WithdrawalStatusResponse,
)

from app.schemas.animals import AnimalResponse

from app.utils.dependecies import get_current_user


router = APIRouter(prefix="", tags=["treatments"])


def determine_withdrawal_type(animal: Animal) -> str:
    # Simple business rule to determine applicable product withdrawal type:
    # - If breed category suggests poultry -> `eggs`
    # - If breed category suggests dairy -> `milk`
    # - Otherwise -> `meat`
    cat = None
    if getattr(animal, "breed", None) and getattr(animal.breed, "animal_category", None):
        cat = animal.breed.animal_category.lower()
    if not cat and getattr(animal, "user", None):
        # fallback: no breed category
        cat = ""

    if any(k in cat for k in ("poultry", "chicken", "hen", "duck")):
        return "eggs"
    if any(k in cat for k in ("dairy", "cow", "buffalo", "goat", "sheep")):
        return "milk"
    return "meat"


def compute_withdrawal_end(treatment_date: datetime, medicine: Medicine, animal: Animal) -> datetime:
    wtype = determine_withdrawal_type(animal)
    field = f"withdrawal_days_{wtype}"
    days = getattr(medicine, field, 0) or 0
    # treat 0 as immediate expiry at treatment_date
    return treatment_date + timedelta(days=int(days))


@router.post("/animals/{animal_id}/treatments", response_model=TreatmentResponse, status_code=status.HTTP_201_CREATED)
def create_treatment(animal_id: int, payload: TreatmentCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    a = db.query(Animal).filter(Animal.animal_id == animal_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Animal not found")
    if a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    med = db.query(Medicine).filter(Medicine.medicine_id == payload.medicine_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found")

    treatment_date = payload.treatment_date or datetime.utcnow()

    withdrawal_end_date = compute_withdrawal_end(treatment_date, med, a)

    new = TreatmentLog(
        animal_id=animal_id,
        medicine_id=med.medicine_id,
        dosage=payload.dosage,
        treatment_date=treatment_date,
        withdrawal_end_date=withdrawal_end_date,
        given_by_user_id=current_user.user_id,
        notes=payload.notes,
    )

    db.add(new)
    db.commit()
    db.refresh(new)

    return TreatmentResponse(
        treatment_id=new.treatment_id,
        animal_id=new.animal_id,
        medicine={
            "medicine_id": med.medicine_id,
            "medicine_name": med.medicine_name,
            "mrl_limit_mg_kg": med.mrl_limit_mg_kg,
        },
        dosage=new.dosage,
        treatment_date=new.treatment_date,
        withdrawal_end_date=new.withdrawal_end_date,
        given_by={"user_id": current_user.user_id, "name": current_user.name},
        notes=new.notes,
    )


@router.get("/animals/treatments/sick", response_model=List[TreatmentResponse])
def list_treatments(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Get all sick animals for the current user
    sick_animals = db.query(Animal).filter(
        Animal.user_id == current_user.user_id,
        Animal.status != "healthy"
    ).all()
    
    if not sick_animals:
        return []

    # Get treatment IDs for all sick animals
    animal_ids = [a.animal_id for a in sick_animals]
    rows = db.query(TreatmentLog).filter(
        TreatmentLog.animal_id.in_(animal_ids)
    ).order_by(TreatmentLog.treatment_date.desc()).all()
    
    out = []
    for r in rows:
        med = db.query(Medicine).filter(Medicine.medicine_id == r.medicine_id).first()
        given = db.query(User).filter(User.user_id == r.given_by_user_id).first()
        out.append(
            TreatmentResponse(
                treatment_id=r.treatment_id,
                animal_id=r.animal_id,
                medicine={
                    "medicine_id": med.medicine_id,
                    "medicine_name": med.medicine_name,
                    "mrl_limit_mg_kg": med.mrl_limit_mg_kg,
                },
                dosage=r.dosage,
                treatment_date=r.treatment_date,
                withdrawal_end_date=r.withdrawal_end_date,
                given_by={"user_id": given.user_id, "name": given.name if given else None},
                notes=r.notes,
            )
        )
    return out


@router.get("/animals/{animal_id}/treatments", response_model=List[TreatmentResponse])
def list_animal_treatments(animal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    animal = db.query(Animal).filter(Animal.animal_id == animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")
    if animal.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    rows = db.query(TreatmentLog).filter(TreatmentLog.animal_id == animal_id).order_by(TreatmentLog.treatment_date.desc()).all()
    out = []
    for r in rows:
        med = db.query(Medicine).filter(Medicine.medicine_id == r.medicine_id).first()
        given = db.query(User).filter(User.user_id == r.given_by_user_id).first()
        out.append(
            TreatmentResponse(
                treatment_id=r.treatment_id,
                animal_id=r.animal_id,
                medicine={
                    "medicine_id": med.medicine_id,
                    "medicine_name": med.medicine_name,
                    "mrl_limit_mg_kg": med.mrl_limit_mg_kg,
                },
                dosage=r.dosage,
                treatment_date=r.treatment_date,
                withdrawal_end_date=r.withdrawal_end_date,
                given_by={"user_id": given.user_id, "name": given.name if given else None},
                notes=r.notes,
            )
        )
    return out


@router.get("/treatments/{treatment_id}", response_model=TreatmentResponse)
def get_treatment(treatment_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    r = db.query(TreatmentLog).filter(TreatmentLog.treatment_id == treatment_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Treatment not found")
    a = db.query(Animal).filter(Animal.animal_id == r.animal_id).first()
    if not a or a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    med = db.query(Medicine).filter(Medicine.medicine_id == r.medicine_id).first()
    given = db.query(User).filter(User.user_id == r.given_by_user_id).first()
    return TreatmentResponse(
        treatment_id=r.treatment_id,
        animal_id=r.animal_id,
        medicine={
            "medicine_id": med.medicine_id,
            "medicine_name": med.medicine_name,
            "mrl_limit_mg_kg": med.mrl_limit_mg_kg,
        },
        dosage=r.dosage,
        treatment_date=r.treatment_date,
        withdrawal_end_date=r.withdrawal_end_date,
        given_by={"user_id": given.user_id, "name": given.name if given else None},
        notes=r.notes,
    )


@router.put("/treatments/{treatment_id}", response_model=TreatmentResponse)
def update_treatment(treatment_id: int, payload: TreatmentUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    r = db.query(TreatmentLog).filter(TreatmentLog.treatment_id == treatment_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Treatment not found")
    a = db.query(Animal).filter(Animal.animal_id == r.animal_id).first()
    if not a or a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    changed = False
    if payload.medicine_id is not None and payload.medicine_id != r.medicine_id:
        med = db.query(Medicine).filter(Medicine.medicine_id == payload.medicine_id).first()
        if not med:
            raise HTTPException(status_code=404, detail="Medicine not found")
        r.medicine_id = med.medicine_id
        changed = True
    else:
        med = db.query(Medicine).filter(Medicine.medicine_id == r.medicine_id).first()

    if payload.dosage is not None:
        r.dosage = payload.dosage
        changed = True

    if payload.treatment_date is not None:
        r.treatment_date = payload.treatment_date
        changed = True

    if payload.notes is not None:
        r.notes = payload.notes
        changed = True

    # Recalculate withdrawal_end_date if treatment_date or medicine changed
    if changed:
        r.withdrawal_end_date = compute_withdrawal_end(r.treatment_date, med, a)

    db.add(r)
    db.commit()
    db.refresh(r)

    given = db.query(User).filter(User.user_id == r.given_by_user_id).first()
    return TreatmentResponse(
        treatment_id=r.treatment_id,
        animal_id=r.animal_id,
        medicine={
            "medicine_id": med.medicine_id,
            "medicine_name": med.medicine_name,
            "mrl_limit_mg_kg": med.mrl_limit_mg_kg,
        },
        dosage=r.dosage,
        treatment_date=r.treatment_date,
        withdrawal_end_date=r.withdrawal_end_date,
        given_by={"user_id": given.user_id, "name": given.name if given else None},
        notes=r.notes,
    )


@router.delete("/treatments/{treatment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_treatment(treatment_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    r = db.query(TreatmentLog).filter(TreatmentLog.treatment_id == treatment_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Treatment not found")
    a = db.query(Animal).filter(Animal.animal_id == r.animal_id).first()
    if not a or a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    db.delete(r)
    db.commit()
    return None


@router.get("/animals/{animal_id}/withdrawal-status", response_model=WithdrawalStatusResponse)
def withdrawal_status(animal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    a = db.query(Animal).filter(Animal.animal_id == animal_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Animal not found")
    if a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    now = datetime.utcnow()
    row = db.query(TreatmentLog).filter(TreatmentLog.animal_id == animal_id, TreatmentLog.withdrawal_end_date != None).order_by(TreatmentLog.withdrawal_end_date.desc()).first()
    if not row or row.withdrawal_end_date <= now:
        return WithdrawalStatusResponse(status="expired", withdrawal_end_date=row.withdrawal_end_date if row else None, remaining_seconds=0, remaining_days=0.0)

    remaining = row.withdrawal_end_date - now
    return WithdrawalStatusResponse(status="active", withdrawal_end_date=row.withdrawal_end_date, remaining_seconds=int(remaining.total_seconds()), remaining_days=round(remaining.total_seconds() / 86400, 3))



@router.get("/users/{user_id}/animals-with-treatments", response_model=List[AnimalResponse])
def get_animals_with_treatments_for_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Ensure target user exists
    target = db.query(User).filter(User.user_id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    # Permission: owner or admin
    try:
        role_name = current_user.role.role_name.lower() if current_user.role else ""
    except Exception:
        role_name = ""
    if current_user.user_id != user_id and role_name != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    animals = (
        db.query(Animal)
        .join(TreatmentLog, TreatmentLog.animal_id == Animal.animal_id)
        .filter(Animal.user_id == user_id)
        .distinct()
        .all()
    )

    return [AnimalResponse.model_validate(a) for a in animals]
