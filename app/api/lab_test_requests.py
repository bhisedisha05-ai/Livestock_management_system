from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.lab_test_requests import LabTestRequest
from app.schemas.lab_test_requests import (
    LabTestRequestCreate,
    LabTestRequestResponse,
    LabTestRequestReject,
    LabTestRequestResultCreate,
)
from app.utils.dependecies import get_current_user
from app.models.user import User
from app.services.lab_test_request_service import (
    create_lab_test_request,
    list_lab_test_requests,
    get_lab_test_request,
    accept_lab_test_request,
    start_lab_test_request,
    complete_lab_test_request,
    reject_lab_test_request,
)

router = APIRouter(prefix="/lab-test-requests", tags=["Lab Test Requests"])


@router.post("/animals/{animal_id}", response_model=LabTestRequestResponse, status_code=status.HTTP_201_CREATED)
def post_lab_test_request(animal_id: int, payload: LabTestRequestCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = create_lab_test_request(db=db, animal_id=animal_id, payload=payload, current_user=current_user)
    return req


@router.get("/", response_model=list[LabTestRequestResponse])
def get_requests(status: str | None = None, priority: str | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = list_lab_test_requests(db=db, current_user=current_user, status=status, priority=priority)
    return rows


@router.post("/{request_id}/accept", response_model=LabTestRequestResponse)
def accept_request(request_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = accept_lab_test_request(db=db, request_id=request_id, current_user=current_user)
    return req


@router.post("/{request_id}/start", response_model=LabTestRequestResponse)
def start_request(request_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = start_lab_test_request(db=db, request_id=request_id, current_user=current_user)
    return req


@router.post("/{request_id}/result")
def submit_result(request_id: int, payload: LabTestRequestResultCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req, lab_test = complete_lab_test_request(db=db, request_id=request_id, payload=payload, current_user=current_user)
    return {"request": req, "test": lab_test}


@router.post("/{request_id}/reject", response_model=LabTestRequestResponse)
def reject_request(request_id: int, payload: LabTestRequestReject, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = reject_lab_test_request(db=db, request_id=request_id, reason=payload.reason, current_user=current_user)
    return req


@router.get("/{request_id}", response_model=LabTestRequestResponse)
def get_request(request_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = get_lab_test_request(db=db, request_id=request_id, current_user=current_user)
    return req
