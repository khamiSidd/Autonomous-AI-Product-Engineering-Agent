import re
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from backend.app.database.models import BootstrapLockRecord, UserRecord
from backend.app.database.session import SessionLocal, init_db
from backend.app.schemas.auth import BootstrapRequest, LoginRequest, UserCreateRequest, UserUpdateRequest
from backend.app.security.auth import (
    audit_access_change,
    create_access_token,
    get_current_user,
    hash_password,
    public_user,
    require_roles,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


def _normalise_email(email: str) -> str:
    value = email.strip().lower()
    if not re.fullmatch(r"[^\\s@]+@[^\\s@]+\\.[^\\s@]+", value):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    return value


@router.get("/bootstrap-status")
def bootstrap_status() -> dict:
    init_db()
    with SessionLocal() as session:
        claimed = session.get(BootstrapLockRecord, "workspace") is not None
        count = session.scalar(select(func.count()).select_from(UserRecord)) or 0
        return {"setup_required": not claimed and count == 0}


@router.post("/bootstrap", status_code=status.HTTP_201_CREATED)
def bootstrap_admin(payload: BootstrapRequest) -> dict:
    """Allow exactly one initial administrator account to claim a new database."""
    init_db()
    email = _normalise_email(payload.email)
    try:
        with SessionLocal() as session:
            session.add(BootstrapLockRecord(lock_id="workspace"))
            session.flush()
            count = session.scalar(select(func.count()).select_from(UserRecord)) or 0
            if count:
                raise HTTPException(status_code=409, detail="Workspace setup has already been completed.")
            user = UserRecord(
                user_id=str(uuid4()),
                email=email,
                full_name=payload.full_name.strip(),
                password_hash=hash_password(payload.password),
                role="admin",
                is_active=True,
            )
            session.add(user)
            session.commit()
            return {
                "access_token": create_access_token(user.user_id),
                "token_type": "bearer",
                "user": public_user(user),
            }
    except IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Workspace setup has already been completed.") from exc


@router.post("/login")
def login(payload: LoginRequest) -> dict:
    init_db()
    email = _normalise_email(payload.email)
    with SessionLocal() as session:
        user = session.scalar(select(UserRecord).where(UserRecord.email == email))
        if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password.")
        return {
            "access_token": create_access_token(user.user_id),
            "token_type": "bearer",
            "user": public_user(user),
        }


@router.get("/me")
def who_am_i(user: UserRecord = Depends(get_current_user)) -> dict:
    return public_user(user)


@router.get("/users")
def list_users(_: UserRecord = Depends(require_roles("admin"))) -> list[dict]:
    init_db()
    with SessionLocal() as session:
        users = session.scalars(select(UserRecord).order_by(UserRecord.created_at.asc())).all()
        return [public_user(user) for user in users]


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    actor: UserRecord = Depends(require_roles("admin")),
) -> dict:
    init_db()
    email = _normalise_email(payload.email)
    full_name = payload.full_name.strip()
    if not full_name:
        raise HTTPException(status_code=422, detail="Full name cannot be blank.")
    user = UserRecord(
        user_id=str(uuid4()),
        email=email,
        full_name=full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    with SessionLocal() as session:
        session.add(user)
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(status_code=409, detail="A user with this email already exists.") from exc
        session.refresh(user)
        result = public_user(user)
    audit_access_change(actor.user_id, "user_created", user.user_id, {"role": user.role, "email": user.email})
    return result


@router.patch("/users/{user_id}")
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    actor: UserRecord = Depends(require_roles("admin")),
) -> dict:
    if payload.role is None and payload.is_active is None:
        raise HTTPException(status_code=400, detail="Supply a role or active-status change.")
    init_db()
    with SessionLocal() as session:
        target = session.get(UserRecord, user_id)
        if target is None:
            raise HTTPException(status_code=404, detail="User not found.")
        previous = {"role": target.role, "is_active": target.is_active}
        if target.user_id == actor.user_id and (
            payload.is_active is False or (payload.role is not None and payload.role != "admin")
        ):
            raise HTTPException(status_code=400, detail="You cannot remove your own administrator access.")
        if payload.role is not None:
            target.role = payload.role
        if payload.is_active is not None:
            target.is_active = payload.is_active
        session.commit()
        session.refresh(target)
        result = public_user(target)
        current = {"role": target.role, "is_active": target.is_active}
    audit_access_change(actor.user_id, "user_updated", user_id, {"before": previous, "after": current})
    return result
