from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.treatment_requests import TreatmentRequest


class AnimalBreed(Base):
    __tablename__ = "animal_breeds"

    breed_id = Column(Integer, primary_key=True, index=True)
    animal_category = Column(String(50), nullable=False)
    breed_name = Column(String(50), nullable=False)

    __table_args__ = (
        UniqueConstraint("animal_category", "breed_name", 
                         name="uq_animal_category_breed"),)
    animals = relationship("Animal", back_populates="breed")


class Animal(Base):
    __tablename__ = "animals"

    animal_id = Column(Integer, primary_key=True, index=True)
    tag_number = Column(String(50), unique=True, nullable=False)

    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )

    breed_id = Column(
        Integer,
        ForeignKey("animal_breeds.breed_id"),
        nullable=True
    )

    age_months = Column(Integer, nullable=True)
    status = Column(String(20), nullable=False, default="healthy")

    created_at = Column(
        DateTime,
        server_default=func.current_timestamp()
    )

    user = relationship("User", back_populates="animals")
    breed = relationship("AnimalBreed", back_populates="animals")

    treatment_logs = relationship(
    "TreatmentLog",back_populates="animal",cascade="all, delete-orphan")

    lab_tests = relationship(
    "LabTest",
    back_populates="animal",
    cascade="all, delete-orphan")

    treatment_requests = relationship(
        "TreatmentRequest",
        back_populates="animal",
        cascade="all, delete-orphan"
    )