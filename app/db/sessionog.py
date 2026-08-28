import logging
from urllib.parse import urlparse

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.settings import Settings

_settings = Settings()

logger = logging.getLogger(__name__)

database_url = _settings.DATABASE_URL
parsed = urlparse(database_url)
if "sslmode=" not in parsed.query:
    separator = "&" if parsed.query else "?"
    database_url = f"{database_url}{separator}sslmode=require"

logger.info("Connecting to PostgreSQL host: %s", _settings.DATABASE_HOST)

engine = create_engine(
    database_url,
    pool_pre_ping=True,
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
    """Import all model modules and create database tables."""

    try:
        import importlib

        importlib.import_module("app.models.user")
        importlib.import_module("app.models.animals")
        importlib.import_module("app.models.medicines")
        importlib.import_module("app.models.lab_tests")
        importlib.import_module("app.models.treatment_logs")
        importlib.import_module("app.models.treatment_requests")
        importlib.import_module("app.models.password_reset")

    except Exception:
        pass

    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        raise RuntimeError(
            "Database connection failed. Check the Neon DATABASE_URL in .env and copy the current connection string "
            f"from the Neon dashboard for host '{_settings.DATABASE_HOST}'."
        ) from exc