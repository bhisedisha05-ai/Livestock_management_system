from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class LabTestType(Base):
    __tablename__ = "lab_test_types"

    test_type_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    unit = Column(String(50), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)

    created_by_user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    created_at = Column(DateTime, server_default=func.current_timestamp())
    updated_at = Column(DateTime, nullable=True)

    created_by = relationship("User")
    requests = relationship("LabTestRequest", back_populates="test_type")
