from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///./livestock_management.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Import all model modules and create SQLite tables."""

    import importlib

    importlib.import_module("app.models.user")
    importlib.import_module("app.models.animals")
    importlib.import_module("app.models.medicines")
    importlib.import_module("app.models.lab_tests")
    importlib.import_module("app.models.lab_test_types")
    importlib.import_module("app.models.lab_test_requests")
    importlib.import_module("app.models.treatment_logs")
    importlib.import_module("app.models.treatment_requests")
    importlib.import_module("app.models.password_reset")

    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    create_tables()
    print("✅ sih_madam.db created successfully")