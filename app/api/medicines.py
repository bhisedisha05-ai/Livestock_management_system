from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Any
import csv
import io
from decimal import Decimal

from app.db.session import get_db
from app.models.user import User
from app.models.medicines import Medicine
from app.schemas.medicines import (
    MedicineCreate,
    MedicineUpdate,
    MedicineResponse,
    BulkUploadResult,
)
from app.utils.dependecies import get_current_user
security = HTTPBearer()


router = APIRouter(prefix="/medicines", tags=["medicines"])

@router.post("", response_model=MedicineResponse, status_code=status.HTTP_201_CREATED)
def create_medicine(payload: MedicineCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # ensure no duplicate name
    existing = db.query(Medicine).filter(func.lower(Medicine.medicine_name) == payload.medicine_name.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="medicine_name already exists")

    m = Medicine(
        medicine_name=payload.medicine_name,
        withdrawal_days_milk=payload.withdrawal_days_milk or 0,
        withdrawal_days_eggs=payload.withdrawal_days_eggs or 0,
        withdrawal_days_meat=payload.withdrawal_days_meat or 0,
        mrl_limit_mg_kg=payload.mrl_limit_mg_kg,
        description=payload.description,
    )

    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.get("", response_model=List[MedicineResponse])
def list_medicines(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    meds = db.query(Medicine).all()
    return meds


@router.get("/{medicine_id}", response_model=MedicineResponse)
def get_medicine(medicine_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = db.query(Medicine).filter(Medicine.medicine_id == medicine_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Medicine not found")
    return m


@router.put("/{medicine_id}", response_model=MedicineResponse)
def update_medicine(medicine_id: int, payload: MedicineUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = db.query(Medicine).filter(Medicine.medicine_id == medicine_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Medicine not found")

    if payload.medicine_name is not None:
        name = payload.medicine_name.strip()
        existing = db.query(Medicine).filter(func.lower(Medicine.medicine_name) == name.lower(), Medicine.medicine_id != medicine_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="medicine_name already exists")
        m.medicine_name = name

    if payload.withdrawal_days_milk is not None:
        m.withdrawal_days_milk = payload.withdrawal_days_milk
    if payload.withdrawal_days_eggs is not None:
        m.withdrawal_days_eggs = payload.withdrawal_days_eggs
    if payload.withdrawal_days_meat is not None:
        m.withdrawal_days_meat = payload.withdrawal_days_meat
    if payload.mrl_limit_mg_kg is not None:
        m.mrl_limit_mg_kg = payload.mrl_limit_mg_kg
    if payload.description is not None:
        m.description = payload.description

    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.delete("/{medicine_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medicine(medicine_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = db.query(Medicine).filter(Medicine.medicine_id == medicine_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Medicine not found")

    db.delete(m)
    db.commit()
    return None


@router.post("/bulk-upload", response_model=BulkUploadResult)
def bulk_upload_medicines(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Expect CSV with headers: medicine_name,withdrawal_days_milk,withdrawal_days_eggs,withdrawal_days_meat,mrl_limit_mg_kg,description
    created = 0
    failures: List[str] = []

    try:
        text_stream = io.TextIOWrapper(file.file, encoding="utf-8")
        reader = csv.DictReader(text_stream)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read CSV file: {e}")

    for idx, row in enumerate(reader, start=1):
        name = (row.get("medicine_name") or "").strip()
        if not name:
            failures.append(f"row {idx}: missing medicine_name")
            continue

        # parse numeric fields safely
        try:
            milk = int(row.get("withdrawal_days_milk") or 0)
            eggs = int(row.get("withdrawal_days_eggs") or 0)
            meat = int(row.get("withdrawal_days_meat") or 0)
            mrl_raw = row.get("mrl_limit_mg_kg")
            if mrl_raw is None or mrl_raw == "":
                raise ValueError("mrl_limit_mg_kg required")
            mrl = Decimal(mrl_raw)
        except Exception as e:
            failures.append(f"row {idx} ({name}): invalid numeric field: {e}")
            continue

        # description: expect JSON string or plain text
        desc_raw = row.get("description")
        desc_val: Any = None
        if desc_raw:
            # try parse as JSON literal via eval-like safe approach: try to decode using pydantic? keep simple: if startswith { or [, attempt json.loads
            import json

            s = desc_raw.strip()
            if s.startswith("{") or s.startswith("["):
                try:
                    desc_val = json.loads(s)
                except Exception:
                    desc_val = {"text": s}
            else:
                desc_val = {"text": s}

        # check duplicate
        exists = db.query(Medicine).filter(func.lower(Medicine.medicine_name) == name.lower()).first()
        if exists:
            failures.append(f"row {idx} ({name}): duplicate")
            continue

        try:
            med = Medicine(
                medicine_name=name,
                withdrawal_days_milk=milk,
                withdrawal_days_eggs=eggs,
                withdrawal_days_meat=meat,
                mrl_limit_mg_kg=mrl,
                description=desc_val,
            )
            db.add(med)
            db.commit()
            created += 1
        except Exception as e:
            db.rollback()
            failures.append(f"row {idx} ({name}): {e}")

    return BulkUploadResult(created=created, failed=len(failures), failures=(failures if failures else None))
