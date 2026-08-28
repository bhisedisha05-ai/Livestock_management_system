from sqlalchemy import Column, Integer, String, Text, Numeric, JSON
from database import Base


class Medicine(Base):
    __tablename__ = "medicines"

    medicine_id = Column(Integer, primary_key=True, index=True)
    medicine_name = Column(String(100), nullable=False)
    withdrawal_days_milk = Column(Integer, nullable=False, default=0)
    withdrawal_days_eggs = Column(Integer, nullable=False, default=0)
    withdrawal_days_meat = Column(Integer, nullable=False, default=0)
    mrl_limit_mg_kg = Column(Numeric(5, 3), nullable=False)
    # store free-form structured data in JSON (e.g. translations, notes, links)
    description = Column(JSON, nullable=True)