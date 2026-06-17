"""REQ10: 관리자 기능은 인증된 관리자 계정만 접근 가능해야 한다."""

from __future__ import annotations

import hashlib

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import AdminUser


def hash_password(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def verify_admin(db: Session, username: str, password: str) -> AdminUser | None:
    admin = db.query(AdminUser).filter(AdminUser.username == username).first()
    if admin and admin.password_hash == hash_password(password):
        return admin
    return None


def get_current_admin(request: Request, db: Session = Depends(get_session)) -> AdminUser:
    admin_id = request.session.get("admin_id")
    if not admin_id:
        raise HTTPException(status_code=401, detail="관리자 인증이 필요합니다")
    admin = db.query(AdminUser).filter(AdminUser.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=401, detail="관리자 인증이 필요합니다")
    return admin
