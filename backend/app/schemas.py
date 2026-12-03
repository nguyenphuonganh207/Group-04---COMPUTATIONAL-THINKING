from pydantic import BaseModel, Field

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterRequest(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254)
    password: str = Field(min_length=6, max_length=256)
    name: str = Field(min_length=1, max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254)
    password: str = Field(max_length=256)


class FirebaseAuthRequest(BaseModel):
    id_token: str = Field(min_length=10)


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
