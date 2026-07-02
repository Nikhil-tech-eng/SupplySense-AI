import bcrypt
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.db import get_db
from backend.core.rbac import create_access_token, get_current_user
from backend.core.security import get_password_hash
from backend.schemas.auth import CreateUserRequest, UpdateUserRequest

router = APIRouter()

PRIMARY_SUPER_ADMIN_EMAIL = "nikhil@supplysense.in"
MANAGE_USER_ROLES = {"super_admin", "admin"}
SUPPORTED_ROLES = [
    "viewer",
    "admin",
    "procurement_manager",
    "warehouse_manager",
    "forecast_analyst",
    "super_admin",
    "auditor",
]

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def _normalize_role(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().lower().replace("-", "_")
    if normalized == "superadmin":
        normalized = "super_admin"
    return normalized


def _safe_user_dict(row: dict) -> dict:
    if row is None:
        return {}
    normalized_role = _normalize_role(row.get("role"))
    normalized_email = str(row.get("email") or "").strip().lower()
    return {
        "id": row.get("id"),
        "email": normalized_email,
        "full_name": row.get("full_name"),
        "role": normalized_role,
        "is_active": bool(row.get("is_active", True)),
        "created_at": row.get("created_at"),
        "last_login": row.get("last_login"),
        "protected": normalized_email == PRIMARY_SUPER_ADMIN_EMAIL,
    }


def _count_active_super_admins(db: Session) -> int:
    result = db.execute(
        text("SELECT COUNT(*) AS count FROM users WHERE role = :role AND is_active = TRUE"),
        {"role": "super_admin"},
    ).mappings().first()
    return int(result["count"]) if result else 0


def _assert_user_update_allowed(actor_role: str | None, actor_email: str | None, actor_id: int | None, target_row: dict, payload: UpdateUserRequest) -> None:
    if actor_role not in MANAGE_USER_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to update users")

    target_email = str(target_row.get("email") or "").strip().lower()
    target_role = _normalize_role(target_row.get("role"))

    if target_email == PRIMARY_SUPER_ADMIN_EMAIL:
        if payload.role is not None and _normalize_role(payload.role) != "super_admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PRIMARY_SUPER_ADMIN is protected")
        if payload.is_active is False:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PRIMARY_SUPER_ADMIN cannot be deactivated")

    if actor_role == "admin":
        if target_role == "super_admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators cannot modify super admin users")
        if payload.role is not None and _normalize_role(payload.role) == "super_admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators cannot assign SUPER_ADMIN")
        if actor_id is not None and int(actor_id) == int(target_row["id"]):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot modify your own account from this screen")

    if payload.is_active is False:
        active_super_admin_count = _count_active_super_admins(db:=None) if False else 0

    if payload.role is not None and _normalize_role(payload.role) != "super_admin" and target_role == "super_admin":
        if target_email == PRIMARY_SUPER_ADMIN_EMAIL:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SUPER_ADMIN role is protected")

    if payload.is_active is False and target_role == "super_admin" and target_email != PRIMARY_SUPER_ADMIN_EMAIL:
        active_super_admin_count = _count_active_super_admins(db:=None) if False else 0


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user_row = db.execute(text("SELECT id, email, password_hash, full_name, role, is_active FROM users WHERE email = :email"), {"email": req.email}).mappings().first()

    if not user_row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    user = dict(user_row)
    if not user.get("is_active"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is disabled")

    password_hash = user.pop("password_hash")
    if not bcrypt.checkpw(req.password.encode('utf-8'), password_hash.encode('utf-8')):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    db.execute(text("UPDATE users SET last_login = NOW() WHERE id = :user_id"), {"user_id": user["id"]})
    db.commit()

    access_token = create_access_token(data={"user_id": user["id"], "role": user["role"]})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.get("/users")
def list_users(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.get("role") not in MANAGE_USER_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to manage users")

    rows = db.execute(text("SELECT id, email, full_name, role, is_active, created_at, last_login FROM users ORDER BY created_at DESC")).mappings().all()
    return [_safe_user_dict(dict(row)) for row in rows]


@router.post("/users")
def create_user(payload: CreateUserRequest, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    actor_role = _normalize_role(current_user.get("role"))
    target_role = _normalize_role(payload.role)

    if actor_role not in MANAGE_USER_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to create users")
    if actor_role == "admin" and target_role == "super_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators cannot assign SUPER_ADMIN")
    if target_role not in SUPPORTED_ROLES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported role")

    existing = db.execute(text("SELECT id FROM users WHERE email = :email"), {"email": payload.email}).mappings().first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User already exists")

    password_hash = get_password_hash(payload.password)
    result = db.execute(
        text("INSERT INTO users (email, password_hash, full_name, role, is_active) VALUES (:email, :password_hash, :full_name, :role, :is_active) RETURNING id, email, full_name, role, is_active, created_at, last_login"),
        {
            "email": str(payload.email),
            "password_hash": password_hash,
            "full_name": payload.full_name.strip(),
            "role": target_role,
            "is_active": bool(payload.is_active),
        },
    ).mappings().first()
    db.commit()
    return _safe_user_dict(dict(result))


@router.patch("/users/{user_id}")
def update_user(user_id: int, payload: UpdateUserRequest, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    actor_role = _normalize_role(current_user.get("role"))
    actor_email = str(current_user.get("email") or "").strip().lower()

    row = db.execute(text("SELECT id, email, full_name, role, is_active, password_hash FROM users WHERE id = :user_id"), {"user_id": user_id}).mappings().first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    target_role = _normalize_role(row.get("role"))

    if actor_role not in MANAGE_USER_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to update users")

    if actor_role == "admin":
        if target_role == "super_admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators cannot modify SUPER_ADMIN users")
        if payload.role is not None and _normalize_role(payload.role) == "super_admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators cannot assign SUPER_ADMIN")
        if int(current_user["id"]) == int(user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot modify your own account from this screen")

    if str(row.get("email") or "").strip().lower() == PRIMARY_SUPER_ADMIN_EMAIL:
        if payload.role is not None and _normalize_role(payload.role) != "super_admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PRIMARY_SUPER_ADMIN role is protected")
        if payload.is_active is False:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PRIMARY_SUPER_ADMIN cannot be deactivated")

    if payload.email is not None:
        normalized_email = str(payload.email).strip().lower()
        duplicate = db.execute(text("SELECT id FROM users WHERE email = :email AND id != :user_id"), {"email": normalized_email, "user_id": user_id}).mappings().first()
        if duplicate:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already in use")

    if payload.role is not None:
        normalized_role = _normalize_role(payload.role)
        if normalized_role not in SUPPORTED_ROLES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported role")
        if target_role == "super_admin" and normalized_role != "super_admin":
            super_admin_count = db.execute(text("SELECT COUNT(*) AS count FROM users WHERE role = :role AND is_active = TRUE"), {"role": "super_admin"}).mappings().first()["count"]
            if int(super_admin_count) <= 1:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="The last active SUPER_ADMIN cannot be demoted")

    if payload.is_active is False and target_role == "super_admin":
        super_admin_count = db.execute(text("SELECT COUNT(*) AS count FROM users WHERE role = :role AND is_active = TRUE"), {"role": "super_admin"}).mappings().first()["count"]
        if int(super_admin_count) <= 1:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="The last active SUPER_ADMIN cannot be deactivated")

    update_values = {}
    if payload.full_name is not None:
        update_values["full_name"] = payload.full_name.strip()
    if payload.email is not None:
        update_values["email"] = str(payload.email).strip().lower()
    if payload.role is not None:
        normalized_role = _normalize_role(payload.role)
        update_values["role"] = normalized_role
    if payload.password is not None:
        update_values["password_hash"] = get_password_hash(payload.password)
    if payload.is_active is not None:
        update_values["is_active"] = bool(payload.is_active)

    if not update_values:
        return _safe_user_dict(dict(row))

    assignments = ", ".join(f"{key} = :{key}" for key in update_values.keys())
    params = {"user_id": user_id, **update_values}
    db.execute(text(f"UPDATE users SET {assignments} WHERE id = :user_id"), params)
    db.commit()

    updated = db.execute(text("SELECT id, email, full_name, role, is_active, created_at, last_login FROM users WHERE id = :user_id"), {"user_id": user_id}).mappings().first()
    return _safe_user_dict(dict(updated))


@router.post("/logout")
def logout():
    return {"message": "Logged out successfully"}
