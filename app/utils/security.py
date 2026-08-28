from datetime import datetime, timedelta
from typing import Optional

from passlib.context import CryptContext
import jwt
import hashlib

from app.settings import Settings

_settings = Settings()

"""
Use bcrypt_sha256 to avoid the 72-byte password length limit of raw bcrypt.
Passlib's `bcrypt_sha256` pre-hashes passwords with SHA-256 before applying bcrypt,
so long passwords are safe and verified transparently.
"""
pwd_context = CryptContext(schemes=["bcrypt_sha256"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    # If incoming plain password is longer than bcrypt's 72-byte limit,
    # pre-hash it with SHA-256 to keep compatibility with how we store long passwords.
    try:
        b = plain_password.encode("utf-8")
    except Exception:
        b = str(plain_password).encode("utf-8")

    if len(b) > 72:
        plain_password = hashlib.sha256(b).hexdigest()

    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    # Ensure password is a string
    try:
        b = password.encode("utf-8")
    except Exception:
        b = str(password).encode("utf-8")

    # bcrypt has a 72-byte input limit. If the password exceeds that,
    # pre-hash with SHA-256 to avoid ValueError and preserve entropy.
    if len(b) > 72:
        password = hashlib.sha256(b).hexdigest()

    return pwd_context.hash(password)


def create_access_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = {"sub": subject}
    now = datetime.utcnow()
    to_encode.update({"iat": now})
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=_settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, _settings.SECRET_KEY, algorithm=_settings.ALGORITHM)
    return encoded_jwt


def create_password_reset_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = {"sub": subject, "type": "reset"}
    now = datetime.utcnow()
    to_encode.update({"iat": now})
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, _settings.SECRET_KEY, algorithm=_settings.ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, _settings.SECRET_KEY, algorithms=[_settings.ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise
    except jwt.InvalidTokenError:
        raise
