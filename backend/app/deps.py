from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .security import decode_token

_bearer = HTTPBearer(auto_error=False)


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)) -> User:
    user_id = decode_token(creds.credentials) if creds else None
    user = db.get(User, user_id) if user_id else None
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def admin_user(user: User = Depends(current_user)) -> User:
    # Role is read from the DATABASE row, never from the token or the client.
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


def staff_user(user: User = Depends(current_user)) -> User:
    """Mentor / teacher access. Admin can also act as staff (so one admin account can demo
    and fix everything, per the project's "admin has full access" requirement)."""
    if user.role not in ("staff", "admin"):
        raise HTTPException(status_code=403, detail="Staff access required")
    return user
