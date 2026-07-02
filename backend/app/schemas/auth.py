from __future__ import annotations

from pydantic import BaseModel


class LoginRequest(BaseModel):
    # email is used as a login username; kept as str so internal domains
    # (e.g. admin@rabbit.local) are accepted.
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


class MeResponse(BaseModel):
    id: int
    email: str
    role: str
