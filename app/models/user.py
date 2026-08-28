from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from database import Base


class Role(Base):
    __tablename__ = "roles"

    role_id = Column(Integer, primary_key=True, index=True)
    role_name = Column(String(50), unique=True, nullable=False)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)

    email = Column(String(120), unique=True, nullable=False, index=True)
    hashed_password = Column(String(1000), nullable=False)

    role_id = Column(
        Integer,
        ForeignKey("roles.role_id"),
        nullable=False,
    )

    phone_number = Column(String(15), unique=True, nullable=False)
    farm_name = Column(String(150), nullable=True)

    created_at = Column(
        DateTime,
        server_default=func.current_timestamp(),
    )

    role = relationship("Role", back_populates="users")

    @property
    def role_name(self) -> str | None:
        return self.role.role_name if self.role else None

    animals = relationship(
        "Animal",
        back_populates="user",
        cascade="all, delete-orphan",
    )