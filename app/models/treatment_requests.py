from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class TreatmentRequest(Base):
    """
    A farmer-initiated request asking a specific veterinarian to treat
    one of their animals. Lifecycle:
        pending -> accepted -> completed
        pending -> rejected
    """
    __tablename__ = "treatment_requests"

    request_id = Column(Integer, primary_key=True, index=True)

    animal_id = Column(
        Integer,
        ForeignKey("animals.animal_id", ondelete="CASCADE"),
        nullable=False
    )

    # Farmer who raised the request (kept separate from animal.user_id so the
    # record is still meaningful even if animal ownership ever changes).
    requested_by_user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    # Veterinarian the request is assigned to.
    veterinarian_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    # Optional medicine the farmer thinks is needed; vet can override this
    # when actually creating the treatment.
    medicine_id = Column(
        Integer,
        ForeignKey("medicines.medicine_id"),
        nullable=True
    )

    reason = Column(Text, nullable=True)

    status = Column(String(20), nullable=False, default="pending")
    # pending | accepted | rejected | completed

    response_notes = Column(Text, nullable=True)

    # Once the vet acts on an accepted request, this links to the resulting
    # treatment log row (populated by POST /treatment-requests/{id}/treatment).
    treatment_id = Column(
        Integer,
        ForeignKey("treatment_logs.treatment_id"),
        nullable=True,
        unique=True
    )

    requested_at = Column(DateTime, server_default=func.current_timestamp())
    responded_at = Column(DateTime, nullable=True)

    animal = relationship("Animal", back_populates="treatment_requests")
    requested_by = relationship("User", foreign_keys=[requested_by_user_id])
    veterinarian = relationship("User", foreign_keys=[veterinarian_id])
    medicine = relationship("Medicine")
    treatment = relationship("TreatmentLog")
