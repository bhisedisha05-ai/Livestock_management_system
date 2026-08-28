import os
from urllib.parse import urlparse

from dotenv import load_dotenv


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=False)


class Settings:
    def __init__(self):
        self.DATABASE_URL = (os.getenv("DATABASE_URL") or "").strip()
        if not self.DATABASE_URL:
            raise RuntimeError(
                "DATABASE_URL is not set. Copy the PostgreSQL connection string from the Neon dashboard "
                "and paste it into the project .env file."
            )

        parsed = urlparse(self.DATABASE_URL)
        if parsed.scheme not in {"postgresql", "postgresql+psycopg2", "postgresql+psycopg2c"}:
            raise RuntimeError(
                "DATABASE_URL must be a PostgreSQL connection string. Use the value from the Neon dashboard."
            )

        self.DATABASE_HOST = parsed.hostname or "<unknown>"
        if not self.DATABASE_HOST or self.DATABASE_HOST.startswith("<"):
            raise RuntimeError(
                "DATABASE_URL is missing the Neon hostname. Copy the complete connection string from the Neon dashboard."
            )

        # Optional auth settings (defaults for local development)
        self.SECRET_KEY = os.getenv("SECRET_KEY", "dev_secret_key")
        self.ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
        self.ALGORITHM = os.getenv("ALGORITHM", "HS256")

        # Email configuration for password reset links
        self.SMTP_HOST = os.getenv("SMTP_HOST")
        self.SMTP_PORT = int(os.getenv("SMTP_PORT", "587")) if os.getenv("SMTP_PORT") else None
        self.SMTP_USERNAME = os.getenv("SMTP_USERNAME")
        self.SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
        self.SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL")
        self.FRONTEND_RESET_URL = os.getenv("FRONTEND_RESET_URL", "http://localhost:3000/reset-password")


settings = Settings()
