from sqlalchemy import Column, Integer, DateTime, Numeric, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class LabTest(Base):
    __tablename__ = "lab_tests"

    test_id = Column(Integer, primary_key=True, index=True)

    animal_id = Column(
        Integer,
        ForeignKey("animals.animal_id", ondelete="CASCADE"),
        nullable=False
    )

    treatment_id = Column(
        Integer,
        ForeignKey("treatment_logs.treatment_id"),
        nullable=True
    )

    test_date = Column(
        DateTime,
        server_default=func.current_timestamp()
    )

    measured_residue_level = Column(
        Numeric(5, 3),
        nullable=False
    )

    is_safe = Column(
        Boolean,
        nullable=False
    )

    tested_by_user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    # Optional link to the canonical test type performed for this LabTest.
    test_type_id = Column(
        Integer,
        ForeignKey("lab_test_types.test_type_id"),
        nullable=True,
    )

    animal = relationship("Animal", back_populates="lab_tests")
    treatment = relationship("TreatmentLog")
    tested_by = relationship("User")
    test_type = relationship("LabTestType")