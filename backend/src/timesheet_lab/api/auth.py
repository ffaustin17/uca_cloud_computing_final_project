"""JWT authentication. Authorization is enforced separately on each owned resource."""

from datetime import timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session as DBSession

from timesheet_lab.shared.config import settings
from timesheet_lab.shared.db import get_session
from timesheet_lab.shared.models import User, now

passwords = PasswordHasher()
bearer = HTTPBearer(auto_error=False)


def issue_token(user: User) -> str:
    return jwt.encode(
        {
            "sub": str(user.id),
            "iat": now(),
            "exp": now() + timedelta(minutes=settings.token_minutes),
            "iss": "timesheet-lab",
            "aud": "timesheet-api",
        },
        settings.jwt_secret,
        algorithm="HS256",
    )


def verify_password(encoded: str, value: str) -> bool:
    try:
        return passwords.verify(encoded, value)
    except (VerificationError, InvalidHashError):
        return False


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: DBSession = Depends(get_session),
) -> User:
    try:
        if credentials is None:
            raise ValueError("Missing token")
        data = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=["HS256"],
            issuer="timesheet-lab",
            audience="timesheet-api",
            options={"require": ["sub", "exp", "iat"]},
        )
        user = session.get(User, UUID(data["sub"]))
        if user is None:
            raise ValueError("Unknown user")
        return user
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(
            401, "Invalid or expired credentials", headers={"WWW-Authenticate": "Bearer"}
        ) from exc
