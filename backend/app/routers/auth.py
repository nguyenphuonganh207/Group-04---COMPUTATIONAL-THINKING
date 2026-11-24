from fastapi import APIRouter, Depends, HTTPException, status

from .. import db
from ..config import settings
from ..deps import get_current_user
from ..schemas import LoginRequest, TokenResponse, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

# Used so a missing account costs the same time as a wrong password.
_DUMMY_HASH = hash_password("not-a-real-password")


def _user_out(user: db.User) -> UserOut:
    return UserOut(id=user.id, email=user.email, name=user.name, is_demo=user.is_demo)


def _token_for(user: db.User) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(user.id), user=_user_out(user))


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest) -> TokenResponse:
    user = db.get_user_by_email(body.email)
    # In demo mode the demo account needs no password ("No password needed").
    if user and user.is_demo and settings.demo_mode:
        return _token_for(user)

    password_ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not password_ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    return _token_for(user)


@router.post("/demo", response_model=TokenResponse)
def demo_login() -> TokenResponse:
    if not settings.demo_mode:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Demo is not available.")
    user = db.get_user_by_email(db.DEMO_EMAIL)
    assert user is not None
    return _token_for(user)


@router.get("/me", response_model=UserOut)
def me(user: db.User = Depends(get_current_user)) -> UserOut:
    return _user_out(user)
