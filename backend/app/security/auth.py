"""Authentication primitives and role-based permission dependencies.

Short-lived HMAC-signed bearer tokens back local workspace sessions. Current user
roles and active status are read from the database on every request. Passwords
are stored as salted PBKDF2-HMAC-SHA256 hashes.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Callable
from uuid import uuid4

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.core.config import settings
from backend.app.database.models import AccessAuditRecord, UserRecord
from backend.app.database.session import SessionLocal, init_db

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "requester": {"issue:create", "issue:read_own", "issue:reply_own", "knowledge:search"},
    "engineer": {"issue:read_all", "issue:reply_all", "ticket:update", "blocker:manage", "followup:complete", "knowledge:search", "management:read"},
    "product_manager": {"issue:read_all", "issue:reply_all", "prd:create", "conflict:create", "blocker:manage", "followup:manage", "knowledge:search", "knowledge:write", "management:read"},
    "stakeholder": {"issue:read_all", "issue:reply_all", "prd:decide", "conflict:resolve", "followup:manage", "management:read", "issue:close", "knowledge:search"},
    "admin": {"*"},
}

_bearer = HTTPBearer(auto_error=False)
# Configure APP_AUTH_SECRET (32+ chars) for stable tokens across restarts.
_TOKEN_SECRET = settings.auth_secret.encode("utf-8") if len(settings.auth_secret) >= 32 else secrets.token_bytes(32)
TOKEN_TTL_SECONDS = 8 * 60 * 60


def hash_password(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")
    salt = secrets.token_bytes(16)
    iterations = 310_000
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    salt_text = base64.urlsafe_b64encode(salt).decode("ascii").rstrip("=")
    derived_text = base64.urlsafe_b64encode(derived).decode("ascii").rstrip("=")
    return "pbkdf2_sha256$" + str(iterations) + "$" + salt_text + "$" + derived_text


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, iterations_text, salt_text, expected_text = encoded.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_text + "=" * (-len(salt_text) % 4))
        expected = base64.urlsafe_b64decode(expected_text + "=" * (-len(expected_text) % 4))
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations_text))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def create_access_token(user_id: str) -> str:
    now = int(time.time())
    header = _encode(b'{"alg":"HS256","typ":"JWT"}')
    payload = _encode(json.dumps(
        {"sub": user_id, "iat": now, "exp": now + TOKEN_TTL_SECONDS},
        separators=(",", ":"),
    ).encode("utf-8"))
    signed = (header + "." + payload).encode("ascii")
    signature = _encode(hmac.new(_TOKEN_SECRET, signed, hashlib.sha256).digest())
    return header + "." + payload + "." + signature


def decode_access_token(token: str) -> str:
    try:
        header, payload, signature = token.split(".")
        signed = (header + "." + payload).encode("ascii")
        expected = _encode(hmac.new(_TOKEN_SECRET, signed, hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid token signature.")
        header_data = json.loads(base64.urlsafe_b64decode(header + "=" * (-len(header) % 4)))
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if header_data.get("alg") != "HS256" or int(claims.get("exp", 0)) <= int(time.time()):
            raise ValueError("Expired or invalid token.")
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject:
            raise ValueError("Invalid token subject.")
        return subject
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def public_user(user: UserRecord) -> dict:
    return {
        "user_id": user.user_id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat(),
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> UserRecord:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = decode_access_token(credentials.credentials)
    init_db()
    with SessionLocal() as session:
        user = session.get(UserRecord, user_id)
        if user is None or not user.is_active:
            raise HTTPException(status_code=401, detail="The user account is unavailable.")
        session.expunge(user)
        return user


def require_roles(*roles: str) -> Callable:
    def dependency(user: UserRecord = Depends(get_current_user)) -> UserRecord:
        if user.role not in roles and user.role != "admin":
            raise HTTPException(status_code=403, detail="Your role does not have permission to perform this action.")
        return user
    return dependency


def audit_access_change(actor_user_id: str, action: str, target_user_id: str, details: dict) -> None:
    init_db()
    with SessionLocal() as session:
        session.add(AccessAuditRecord(
            audit_id=str(uuid4()),
            actor_user_id=actor_user_id,
            action=action,
            target_user_id=target_user_id,
            details=details,
        ))
        session.commit()
