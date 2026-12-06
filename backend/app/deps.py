import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Use as a dependency on every protected route (receipts, budgets, ...)."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None:
        raise unauthorized
    raw_user_id = decode_access_token(creds.credentials)
    if not raw_user_id:
        raise unauthorized
    try:
        user_uuid = uuid.UUID(raw_user_id)
    except ValueError as exc:
        raise unauthorized from exc
    user = db.get(User, user_uuid)
    if user is None:
        raise unauthorized
    return user


def get_optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated User if Bearer token is present, or None when unauthenticated.

    If a Bearer token IS supplied but invalid/expired, still raises 401 so real accounts
    never silently fall back to the demo workspace.
    """
    if creds is None:
        return None
    return get_current_user(creds=creds, db=db)


def use_db_store(user: User | None) -> bool:
    """True for every real (non-demo) account; Demo & unauthenticated use the demo store."""
    return isinstance(user, User) and not user.is_demo
