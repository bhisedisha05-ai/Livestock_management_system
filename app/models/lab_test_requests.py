from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class LabTestRequest(Base):
    __tablename__ = "lab_test_requests"

    request_id = Column(Integer, primary_key=True, index=True)

    animal_id = Column(
        Integer,
        ForeignKey("animals.animal_id", ondelete="CASCADE"),
        nullable=False,
    )

    treatment_id = Column(
        Integer,
        ForeignKey("treatment_logs.treatment_id"),
        nullable=True,
    )

    test_type_id = Column(
        Integer,
        ForeignKey("lab_test_types.test_type_id"),
        nullable=False,
    )

    requested_by_user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    assigned_to_user_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)

    status = Column(String(30), nullable=False, default="pending")
    priority = Column(String(30), nullable=False, default="normal")

    request_notes = Column(Text, nullable=True)

    requested_at = Column(DateTime, server_default=func.current_timestamp())
    accepted_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    completed_test_id = Column(Integer, ForeignKey("lab_tests.test_id"), nullable=True)

    # Relationships
    animal = relationship("Animal")
    treatment = relationship("TreatmentLog")
    test_type = relationship("LabTestType", back_populates="requests")
    requested_by = relationship("User", foreign_keys=[requested_by_user_id])
    assigned_to = relationship("User", foreign_keys=[assigned_to_user_id])
    completed_test = relationship("LabTest", foreign_keys=[completed_test_id])
