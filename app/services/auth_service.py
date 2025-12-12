# app/services/auth_service.py
import hashlib
from passlib.context import CryptContext
from datetime import datetime, timedelta
from jose import jwt
from app.config import settings
from typing import Dict

# Use Argon2 (modern and avoids bcrypt 72-byte limit)
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def _pre_hash_password(password: str) -> bytes:
    """
    Optional pre-hash step: converts variable-length password into fixed-length bytes.
    Argon2 can accept long inputs, so this is optional — but safe to keep.
    """
    sha_hex = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return sha_hex.encode("utf-8")


def hash_password(password: str) -> str:
    """
    Hash password using Argon2 (pre-hash retained for stability).
    """
    pre_hashed = _pre_hash_password(password)
    # passlib accepts bytes
    return pwd_context.hash(pre_hashed)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    pre_hashed = _pre_hash_password(plain_password)
    return pwd_context.verify(pre_hashed, hashed_password)


def create_access_token(subject: Dict, expires_delta: int | None = None) -> str:
    expire = datetime.utcnow() + timedelta(
        minutes=expires_delta or settings.JWT_EXPIRE_MINUTES
    )
    to_encode = subject.copy()
    to_encode.update({"exp": expire})
    token = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token
# in auth_service.py (append)
def create_access_token(subject: dict, expires_delta: int | None = None) -> str:
    from datetime import datetime, timedelta
    expire = datetime.utcnow() + timedelta(
        minutes=expires_delta or settings.JWT_EXPIRE_MINUTES
    )
    to_encode = subject.copy()
    to_encode.update({"exp": expire})
    token = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token
