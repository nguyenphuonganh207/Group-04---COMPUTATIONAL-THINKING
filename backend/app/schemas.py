from pydantic import BaseModel, Field, model_validator

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterRequest(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254)
    password: str = Field(min_length=6, max_length=256)
    name: str = Field(min_length=1, max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254)
    password: str = Field(max_length=256)


class GoogleAuthRequest(BaseModel):
    credential: str | None = Field(default=None, max_length=8192)
    id_token: str | None = Field(default=None, max_length=8192)

    @model_validator(mode="after")
    def _ensure_token(self) -> "GoogleAuthRequest":
        token = (self.credential or self.id_token or "").strip()
        if not token:
            raise ValueError("Missing Google credential.")
        self.credential = token
        return self


class AuthProvidersResponse(BaseModel):
    demo_mode: bool
    google_enabled: bool
    google_client_id: str | None = None


class UserOut(BaseModel):
    id: str
    email: str
    name: str
    is_demo: bool
    auth_provider: str = "local"
    avatar_url: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class MonthSummary(BaseModel):
    month: str
    total_spent_cents: int
    receipts_count: int
    budget_left_cents: int
