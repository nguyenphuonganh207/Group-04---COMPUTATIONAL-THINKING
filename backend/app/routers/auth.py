from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import DEMO_EMAIL, get_db
from ..deps import get_current_user
from ..firebase_auth import verify_firebase_id_token
from ..models import User
from ..schemas import (
    FirebaseAuthRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

# Used so a missing account costs the same time as a wrong password.
_DUMMY_HASH = hash_password("not-a-real-password")


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        email=user.email,
        name=user.name,
        is_demo=user.is_demo,
        auth_provider=user.auth_provider,
        avatar_url=user.avatar_url,
    )


def _token_for(user: User) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(str(user.id)), user=_user_out(user))


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = body.email.strip().lower()
    name = body.name.strip()
    if not name:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Name must not be empty.")

    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "An account with this email already exists.",
        )

    user = User(
        email=email,
        name=name,
        password_hash=hash_password(body.password),
        auth_provider="local",
        email_verified=False,
        is_demo=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_for(user)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = body.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))

    # In demo mode the demo account needs no password ("No password needed").
    if user and user.is_demo and settings.demo_mode:
        return _token_for(user)

    if user and not user.password_hash:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "This account uses Google Sign-In. Please sign in with Google.",
        )

    password_ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not password_ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    return _token_for(user)


@router.post("/google", response_model=TokenResponse)
def google_firebase_auth(
    body: FirebaseAuthRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Sign in or sign up with a Firebase Google ID token."""
    claims = verify_firebase_id_token(body.id_token)
    firebase_uid = str(claims["uid"])
    email = str(claims["email"]).strip().lower()
    name = str(claims.get("name") or email.split("@")[0]).strip()[:120]
    avatar_url = claims.get("picture")
    email_verified = bool(claims.get("email_verified", True))

    user = db.scalar(select(User).where(User.firebase_uid == firebase_uid))
    if user is None:
        user = db.scalar(select(User).where(User.email == email))

    if user is None:
        user = User(
            email=email,
            name=name,
            password_hash=None,
            firebase_uid=firebase_uid,
            auth_provider="google",
            avatar_url=avatar_url,
            email_verified=email_verified,
            is_demo=False,
        )
        db.add(user)
    else:
        user.firebase_uid = firebase_uid
        if avatar_url:
            user.avatar_url = avatar_url
        if email_verified:
            user.email_verified = True
        if user.password_hash and user.auth_provider == "local":
            user.auth_provider = "both"

    db.commit()
    db.refresh(user)
    return _token_for(user)


@router.post("/demo", response_model=TokenResponse)
def demo_login(db: Session = Depends(get_db)) -> TokenResponse:
    if not settings.demo_mode:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Demo is not available.")
    user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Demo user not initialized.")
    return _token_for(user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return _user_out(user)
