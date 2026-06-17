from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import verify_admin
from app.database import get_session

router = APIRouter()
templates = Jinja2Templates(directory="app/web/templates")


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse(request, "login.html", {"error": None})


@router.post("/login")
def login_submit(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_session)):
    admin = verify_admin(db, username, password)
    if admin is None:
        return templates.TemplateResponse(
            request, "login.html", {"error": "아이디 또는 비밀번호가 올바르지 않습니다"}, status_code=401
        )
    request.session["admin_id"] = admin.id
    request.session["admin_username"] = admin.username
    return RedirectResponse(url="/dashboard", status_code=303)


@router.post("/logout")
@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)
