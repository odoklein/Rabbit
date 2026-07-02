"""Shared FastAPI dependencies: DB session, current user, RBAC guards."""
from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database import get_db
from app.models import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=True)

# Role ranking for hierarchical checks (admin > operator > viewer).
_ROLE_RANK = {UserRole.viewer: 0, UserRole.operator: 1, UserRole.admin: 2}


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    user = db.query(User).filter(User.email == payload["sub"]).one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")
    return user


def require_role(minimum: UserRole):
    """Dependency factory enforcing a minimum role."""

    def _guard(user: User = Depends(get_current_user)) -> User:
        if _ROLE_RANK[user.role] < _ROLE_RANK[minimum]:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, f"Requires {minimum.value} role or higher"
            )
        return user

    return _guard


require_viewer = require_role(UserRole.viewer)
require_operator = require_role(UserRole.operator)
require_admin = require_role(UserRole.admin)
