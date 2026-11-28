"""Demo auth: argon2 hashes, HS256 JWT, role checks, throttled re-authentication."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterator, Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.errors import ProblemError
from app.models.tables import User
from app.schemas.enums import ActorType, UserRole
from app.services.patch_engine import Actor

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def create_token(user: User) -> str:
    s = get_settings()
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user.id), "role": user.role, "iat": now, "exp": now + timedelta(minutes=s.jwt_ttl_min)},
                      s.effective_jwt_secret(), algorithm="HS256")


def verify_credentials(db: Session, user: Optional[User], password: str) -> bool:
    """Check a password with attempt throttling. Writes the counters; the caller commits."""
    s = get_settings()
    if user is None or not user.is_active:
        return False
    now = datetime.now(timezone.utc)
    if user.locked_until and user.locked_until > now:
        raise ProblemError(429, "ACCOUNT_LOCKED", "Too many attempts", "Too many failed attempts. Try again in a few minutes.")
    try:
        _hasher.verify(user.password_hash, password)
    except (VerificationError, InvalidHashError):
        user.failed_attempts += 1
        if user.failed_attempts >= s.max_login_attempts:
            user.locked_until = now + timedelta(minutes=s.login_lock_minutes)
            user.failed_attempts = 0
        db.flush()
        return False
    user.failed_attempts, user.locked_until = 0, None
    db.flush()
    return True


def current_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise ProblemError(401, "UNAUTHENTICATED", "Sign-in required")
    try:
        claims = jwt.decode(authorization[7:], get_settings().effective_jwt_secret(), algorithms=["HS256"])
    except jwt.PyJWTError:
        raise ProblemError(401, "INVALID_TOKEN", "Session expired", "Please sign in again.")
    user = db.execute(select(User).where(User.id == claims["sub"])).scalar_one_or_none()
    if user is None or not user.is_active:
        raise ProblemError(401, "INVALID_TOKEN", "Session expired", "Please sign in again.")
    return user


def require_qp(user: User = Depends(current_user)) -> User:
    if user.role != UserRole.QP_APPROVER.value:
        raise ProblemError(403, "FORBIDDEN", "Qualified Person required", "This action requires the QP / QA Approver role.")
    return user


def actor_for(user: User) -> Actor:
    kind = ActorType.QUALIFIED_PERSON.value if user.role == UserRole.QP_APPROVER.value else ActorType.USER.value
    return Actor(kind, str(user.id), user.display_name)
