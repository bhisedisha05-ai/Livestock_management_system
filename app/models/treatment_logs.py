from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


class TreatmentLog(Base):
    __tablename__ = "treatment_logs"

    treatment_id = Column(Integer, primary_key=True, index=True)

    animal_id = Column(
        Integer,
        ForeignKey("animals.animal_id", ondelete="CASCADE"),
        nullable=False
    )
    
    medicine_id = Column(
        Integer,
        ForeignKey("medicines.medicine_id"),
        nullable=False
    )

    dosage = Column(String(50), nullable=False)

    treatment_date = Column(
        DateTime,
        nullable=False
    )

    withdrawal_end_date = Column(
        DateTime,
        nullable=False
    )

    given_by_user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    notes = Column(Text, nullable=True)

    animal = relationship("Animal", back_populates="treatment_logs")
    medicine = relationship("Medicine")
    given_by = relationship("User")