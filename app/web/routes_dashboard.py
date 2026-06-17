from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import get_current_admin
from app.database import get_session
from app.models import AdminUser, Room, Student
from app.services import appeal_service, noshow_service, reservation_service, violation_service

router = APIRouter()
templates = Jinja2Templates(directory="app/web/templates")


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    date: str | None = None,
    room_id: str | None = None,
    db: Session = Depends(get_session),
    admin: AdminUser = Depends(get_current_admin),
):
    """SC01: 관리자 예약·이용 현황 조회 (REQ01, REQ02, REQ12)."""
    target_date = dt.date.fromisoformat(date) if date else dt.date.today()
    room_id_int = int(room_id) if room_id else None
    reservations = reservation_service.list_reservations(db, target_date, room_id_int)
    rooms = db.query(Room).order_by(Room.name).all()
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "admin": admin,
            "rooms": rooms,
            "reservations": reservations,
            "selected_date": target_date.isoformat(),
            "selected_room_id": room_id_int,
            "no_reservations": len(reservations) == 0,
        },
    )


@router.get("/noshow", response_class=HTMLResponse)
def noshow_list(request: Request, db: Session = Depends(get_session), admin: AdminUser = Depends(get_current_admin)):
    """SC02: 노쇼 감지 목록 조회 및 경고 발송 화면."""
    pending = noshow_service.list_pending_noshow(db)
    return templates.TemplateResponse(request, "noshow.html", {"admin": admin, "pending": pending})


@router.post("/noshow/{reservation_id}/warn")
def noshow_warn(
    reservation_id: int,
    db: Session = Depends(get_session),
    admin: AdminUser = Depends(get_current_admin),
):
    """SC02: 관리자가 노쇼 학생에게 경고를 발송한다. (REQ04)"""
    noshow_service.warn_noshow(db, reservation_id, admin.username)
    db.commit()
    return RedirectResponse(url="/noshow", status_code=303)


@router.get("/violations", response_class=HTMLResponse)
def violations_overview(
    request: Request,
    db: Session = Depends(get_session),
    admin: AdminUser = Depends(get_current_admin),
):
    """SC03: 위반 이력이 있는 학생 전체 목록 조회 화면."""
    entries = violation_service.list_students_with_violations(db)
    return templates.TemplateResponse(
        request,
        "violations_overview.html",
        {"admin": admin, "entries": entries, "threshold": violation_service.RESTRICTION_THRESHOLD},
    )


@router.get("/students/{student_id}/violations", response_class=HTMLResponse)
def student_violations(
    student_id: int,
    request: Request,
    db: Session = Depends(get_session),
    admin: AdminUser = Depends(get_current_admin),
):
    """SC03: 학생별 위반 이력 조회 화면."""
    student = db.query(Student).filter(Student.id == student_id).first()
    violations = violation_service.list_violations(db, student_id)
    warning_count = sum(1 for v in violations if v.type == "NOSHOW_WARNING")
    return templates.TemplateResponse(
        request,
        "violations.html",
        {
            "admin": admin,
            "student": student,
            "violations": violations,
            "warning_count": warning_count,
            "threshold": violation_service.RESTRICTION_THRESHOLD,
        },
    )


@router.post("/students/{student_id}/restrict")
def student_restrict(
    student_id: int,
    request: Request,
    db: Session = Depends(get_session),
    admin: AdminUser = Depends(get_current_admin),
):
    """SC03: 누적 위반 3회 이상 학생에게 이용 제한 적용. (REQ06)"""
    error = None
    try:
        violation_service.apply_restriction(db, student_id, admin.username)
        db.commit()
    except (violation_service.AlreadyRestrictedError, violation_service.InsufficientViolationsError) as exc:
        db.rollback()
        error = str(exc)
    if error:
        student = db.query(Student).filter(Student.id == student_id).first()
        violations = violation_service.list_violations(db, student_id)
        warning_count = sum(1 for v in violations if v.type == "NOSHOW_WARNING")
        return templates.TemplateResponse(
            request,
            "violations.html",
            {
                "admin": admin,
                "student": student,
                "violations": violations,
                "warning_count": warning_count,
                "threshold": violation_service.RESTRICTION_THRESHOLD,
                "error": error,
            },
            status_code=400,
        )
    return RedirectResponse(url=f"/students/{student_id}/violations", status_code=303)


@router.get("/appeals", response_class=HTMLResponse)
def appeals_list(request: Request, db: Session = Depends(get_session), admin: AdminUser = Depends(get_current_admin)):
    """SC04: 이의 신청 목록 조회."""
    appeals = appeal_service.list_appeals(db)
    db.commit()  # 자동 반려 전환분 저장
    return templates.TemplateResponse(request, "appeals.html", {"admin": admin, "appeals": appeals})


@router.post("/appeals/{appeal_id}/decide")
def appeals_decide(
    appeal_id: int,
    decision: str = Form(...),
    db: Session = Depends(get_session),
    admin: AdminUser = Depends(get_current_admin),
):
    """SC04: 이의 신청 승인(제재 철회)/반려(제재 유지) 처리. (REQ09)"""
    approve = decision == "approve"
    appeal_service.decide_appeal(db, appeal_id, approve, admin.username)
    db.commit()
    return RedirectResponse(url="/appeals", status_code=303)
