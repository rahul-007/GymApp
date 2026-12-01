import logging
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import User

ALGORITHM = "HS256"
log = logging.getLogger(__name__)
bearer = HTTPBearer(auto_error=False)

# Used to keep login timing similar when the email does not exist.
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt()).decode()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str | None) -> bool:
    return bcrypt.checkpw(password.encode(), (password_hash or _DUMMY_HASH).encode()) and password_hash is not None


def create_access_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({"sub": str(user_id), "exp": expires}, settings.secret_key, algorithm=ALGORITHM)


def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    if creds is None:
        raise unauthorized
    try:
        payload = jwt.decode(creds.credentials, settings.secret_key, algorithms=[ALGORITHM])
        user = db.get(User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError) as e:
        log.warning("token rejected", extra={"extra_fields": {"reason": type(e).__name__}})
        raise unauthorized
    if user is None:
        log.warning("token rejected", extra={"extra_fields": {"reason": "user_not_found"}})
        raise unauthorized
    request.state.user_id = user.id  # read by the request-logging middleware
    return user


class RateLimit:
    """In-memory sliding window per client IP; per process, so enough for a single-instance MVP."""

    def __init__(self, attempts: int, seconds: int):
        self.attempts, self.seconds = attempts, seconds
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def __call__(self, request: Request) -> None:
        now = time.monotonic()
        q = self.hits[request.client.host if request.client else "unknown"]
        while q and now - q[0] > self.seconds:
            q.popleft()
        if len(q) >= self.attempts:
            log.warning("auth rate limit hit", extra={"extra_fields": {"client": request.client.host if request.client else None}})
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Please wait a minute.")
        q.append(now)


auth_limit = RateLimit(attempts=10, seconds=60)
