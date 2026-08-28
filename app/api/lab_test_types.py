from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.lab_test_types import LabTestType
from app.schemas.lab_test_types import (
    LabTestTypeCreate,
    LabTestTypeUpdate,
    LabTestTypeResponse,
)
from app.utils.dependecies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/lab-test-types", tags=["Lab Test Types"])


def _require_lab_tech(user: User):
    try:
        rn = (user.role.role_name or "").strip().lower()
    except Exception:
        rn = ""
    if rn not in ("lab technician", "laboratory technician", "lab_technician", "lab") and rn != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")


@router.post("/", response_model=LabTestTypeResponse, status_code=status.HTTP_201_CREATED)
def create_test_type(payload: LabTestTypeCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_lab_tech(current_user)

    existing = db.query(LabTestType).filter(LabTestType.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Test type already exists")

    t = LabTestType(
        name=payload.name,
        description=payload.description,
        unit=payload.unit,
        created_by_user_id=current_user.user_id,
    )
    db.add(t)
    try:
        db.commit()
        db.refresh(t)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to create test type")

    return t


@router.get("/", response_model=list[LabTestTypeResponse])
def list_test_types(db: Session = Depends(get_db)):
    rows = db.query(LabTestType).filter(LabTestType.is_active == True).order_by(LabTestType.name.asc()).all()
    return rows


@router.put("/{test_type_id}", response_model=LabTestTypeResponse)
def update_test_type(test_type_id: int, payload: LabTestTypeUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_lab_tech(current_user)
    t = db.query(LabTestType).filter(LabTestType.test_type_id == test_type_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Test type not found")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(t, k, v)
    t.updated_at = datetime.utcnow()
    try:
        db.commit()
        db.refresh(t)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to update test type")

    return t


@router.delete("/{test_type_id}")
def deactivate_test_type(test_type_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_lab_tech(current_user)
    t = db.query(LabTestType).filter(LabTestType.test_type_id == test_type_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Test type not found")
    t.is_active = False
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to deactivate test type")
    return {"ok": True}
