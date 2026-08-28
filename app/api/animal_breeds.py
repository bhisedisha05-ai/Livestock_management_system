from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.session import get_db
from app.models.animals import AnimalBreed
from app.schemas.animals import AnimalBreedResponse


router = APIRouter(prefix="/animal-breeds", tags=["animal-breeds"])


@router.get("", response_model=List[AnimalBreedResponse])
def list_breeds(animal_category: Optional[str] = Query(None), db: Session = Depends(get_db)):
    q = db.query(AnimalBreed)
    if animal_category:
        q = q.filter(AnimalBreed.animal_category == animal_category)
    breeds = q.all()
    return breeds


@router.get("/{breed_id}", response_model=AnimalBreedResponse)
def get_breed(breed_id: int, db: Session = Depends(get_db)):
    b = db.query(AnimalBreed).filter(AnimalBreed.breed_id == breed_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Breed not found")
    return b
