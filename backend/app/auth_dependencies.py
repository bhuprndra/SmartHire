import sqlite3

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .database import get_request_db
from .security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: sqlite3.Connection = Depends(get_request_db),
) -> dict:
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise unauthorized from None

    username = payload.get("sub")
    if not isinstance(username, str) or not username:
        raise unauthorized
    user = db.execute(
        "SELECT username, role FROM users WHERE username = ?", (username,)
    ).fetchone()
    if user is None or user["role"] != payload.get("role"):
        raise unauthorized
    return dict(user)


def require_roles(*allowed_roles: str):
    """Build a dependency that requires one of the permitted roles."""
    if not allowed_roles or not set(allowed_roles) <= {"admin", "candidate", "interviewer"}:
        raise ValueError("Invalid allowed roles")

    def check_role(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user["role"] not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user

    return check_role


require_admin = require_roles("admin")
require_interviewer = require_roles("interviewer")
require_candidate = require_roles("candidate")


def require_candidate_owner(
    username: str,
    current_user: dict = Depends(require_candidate),
) -> dict:
    if current_user["username"] != username:
        raise HTTPException(status_code=403, detail="Cannot access another candidate's records")
    return current_user
