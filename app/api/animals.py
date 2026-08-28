from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List

from app.db.session import get_db
from app.models.animals import Animal, AnimalBreed
from app.models.user import User
from app.schemas.animals import (
    AnimalCreate,
    AnimalUpdate,
    AnimalResponse,
    AnimalStatusUpdate,
)
from app.utils.dependecies import get_current_user
security = HTTPBearer()

router = APIRouter(prefix="/animals", tags=["animals"])

@router.post("", response_model=AnimalResponse, status_code=status.HTTP_201_CREATED)
def create_animal(payload: AnimalCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Resolve or create breed by name if provided
    breed_id = None
    if payload.breed_name is not None:
        breed_name = payload.breed_name.strip()
        if not breed_name:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="breed_name must not be blank")
        # accept optional category; if provided, match by both name and category
        category = None
        if getattr(payload, "animal_category", None) is not None:
            category = payload.animal_category.strip()
            if not category:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="animal_category must not be blank")

        if category:
            breed = db.query(AnimalBreed).filter(
                func.lower(AnimalBreed.breed_name) == breed_name.lower(),
                func.lower(AnimalBreed.animal_category) == category.lower(),
            ).first()
        else:
            breed = db.query(AnimalBreed).filter(func.lower(AnimalBreed.breed_name) == breed_name.lower()).first()

        if not breed:
            # create a new breed with provided category or default
            breed = AnimalBreed(animal_category=category or "unknown", breed_name=breed_name)
            db.add(breed)
            try:
                db.flush()
            except Exception:
                db.rollback()
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not create breed")
        breed_id = breed.breed_id

    # Check duplicate tag
    existing = db.query(Animal).filter(Animal.tag_number == payload.tag_number).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="tag_number already exists")

    animal = Animal(
        tag_number=payload.tag_number,
        breed_id=breed_id,
        age_months=payload.age_months,
        user_id=current_user.user_id,
    )

    db.add(animal)
    db.commit()
    db.refresh(animal)

    return animal


@router.get("", response_model=List[AnimalResponse])
def list_animals(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    animals = db.query(Animal).filter(Animal.user_id == current_user.user_id).all()
    return animals


@router.get("/my-summary", response_model=List[dict])
def list_my_animals_with_status(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    animals = db.query(Animal).filter(Animal.user_id == current_user.user_id).all()
    items = []
    for animal in animals:
        latest_request = (
            db.query(Animal)
            .filter(Animal.animal_id == animal.animal_id)
            .first()
        )
        latest_request = None
        request = (
            db.query(__import__('app.models.treatment_requests', fromlist=['TreatmentRequest']).TreatmentRequest)
            .filter(__import__('app.models.treatment_requests', fromlist=['TreatmentRequest']).TreatmentRequest.animal_id == animal.animal_id)
            .order_by(__import__('app.models.treatment_requests', fromlist=['TreatmentRequest']).TreatmentRequest.requested_at.desc())
            .first()
        )
        assigned_vet = None
        if request is not None:
            vet = db.query(User).filter(User.user_id == request.veterinarian_id).first()
            assigned_vet = {"user_id": vet.user_id, "name": vet.name} if vet else None
        items.append({
            "animal_id": animal.animal_id,
            "tag_number": animal.tag_number,
            "status": animal.status,
            "breed": {"breed_id": animal.breed.breed_id, "animal_category": animal.breed.animal_category, "breed_name": animal.breed.breed_name} if animal.breed else None,
            "assigned_veterinarian": assigned_vet,
            "latest_request_status": request.status if request else None,
            "latest_request_id": request.request_id if request else None,
        })
    return items

@router.get("/{animal_id}", response_model=AnimalResponse)
def get_animal(animal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    a = db.query(Animal).filter(Animal.animal_id == animal_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Animal not found")
    if a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    return a


@router.put("/{animal_id}", response_model=AnimalResponse)
def update_animal(animal_id: int, payload: AnimalUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    a = db.query(Animal).filter(Animal.animal_id == animal_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Animal not found")
    if a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    # If updating breed_name, resolve or create
    if payload.breed_name is not None:
        breed_name = payload.breed_name.strip()
        if not breed_name:
            raise HTTPException(status_code=400, detail="breed_name must not be blank")

        category = None
        if getattr(payload, "animal_category", None) is not None:
            category = payload.animal_category.strip()
            if not category:
                raise HTTPException(status_code=400, detail="animal_category must not be blank")

        if category:
            breed = db.query(AnimalBreed).filter(
                func.lower(AnimalBreed.breed_name) == breed_name.lower(),
                func.lower(AnimalBreed.animal_category) == category.lower(),
            ).first()
        else:
            breed = db.query(AnimalBreed).filter(func.lower(AnimalBreed.breed_name) == breed_name.lower()).first()

        if not breed:
            breed = AnimalBreed(animal_category=category or "unknown", breed_name=breed_name)
            db.add(breed)
            try:
                db.flush()
            except Exception:
                db.rollback()
                raise HTTPException(status_code=500, detail="Could not create breed")
        # assign resolved breed id
        a.breed_id = breed.breed_id

    # If updating tag_number, ensure uniqueness
    if payload.tag_number:
        existing = db.query(Animal).filter(Animal.tag_number == payload.tag_number, Animal.animal_id != animal_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="tag_number already exists")
        a.tag_number = payload.tag_number

    # breed handled above when payload.breed_name provided

    if payload.age_months is not None:
        a.age_months = payload.age_months

    if payload.status is not None:
        st = payload.status.lower()
        allowed = {"healthy", "sick", "under_treatment", "recovered"}
        if st not in allowed:
            raise HTTPException(status_code=400, detail="Invalid status value")
        a.status = st

    db.add(a)
    db.commit()
    db.refresh(a)
    return a


@router.delete("/{animal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_animal(animal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    a = db.query(Animal).filter(Animal.animal_id == animal_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Animal not found")
    if a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    db.delete(a)
    db.commit()
    return None


@router.patch("/{animal_id}/status", response_model=AnimalResponse)
def patch_animal_status(animal_id: int, payload: AnimalStatusUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    a = db.query(Animal).filter(Animal.animal_id == animal_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Animal not found")
    if a.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    a.status = payload.status
    db.add(a)
    db.commit()
    db.refresh(a)
    return a
