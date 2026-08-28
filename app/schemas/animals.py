from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, validator
from app.schemas.auth import UserOut


class AnimalBreedResponse(BaseModel):
    breed_id: int
    animal_category: str
    breed_name: str

    class Config:
        from_attributes = True


class AnimalCreate(BaseModel):
    tag_number: str = Field(..., min_length=1, max_length=50)
    # Accept breed name instead of breed_id; if provided and not found, API will create it
    breed_name: Optional[str]
    animal_category: Optional[str]
    age_months: Optional[int] = Field(None, ge=0)

    @validator("tag_number")
    def tag_must_not_be_blank(cls, v):
        if not v or not v.strip():
            raise ValueError("tag_number must not be blank")
        return v.strip()


class AnimalUpdate(BaseModel):
    tag_number: Optional[str] = Field(None, min_length=1, max_length=50)
    breed_name: Optional[str]
    animal_category: Optional[str]
    age_months: Optional[int] = Field(None, ge=0)
    status: Optional[str]

    @validator("tag_number")
    def tag_strip(cls, v):
        if v is None:
            return v
        return v.strip()


class AnimalStatusUpdate(BaseModel):
    status: str

    @validator("status")
    def status_allowed(cls, v):
        v = v.lower()
        allowed = {"healthy", "sick", "under_treatment", "recovered"}
        if v not in allowed:
            raise ValueError("status must be one of: healthy, sick, under_treatment, recovered")
        return v


class AnimalResponse(BaseModel):
    animal_id: int
    tag_number: str
    user_id: int
    breed: Optional[AnimalBreedResponse]
    breed_id: Optional[int]
    age_months: Optional[int]
    status: str
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class CategoryCount(BaseModel):
    animal_category: str
    count: int
    tag_numbers: Optional[list[str]] = None

    class Config:
        from_attributes = True


class AnimalsSummary(BaseModel):
    count: int
    animals: list[AnimalResponse]
    category_counts: Optional[list[CategoryCount]] = None
    user: Optional[UserOut] = None

    class Config:
        from_attributes = True
