"""SC04: 이의 신청 처리 (REQ08, REQ09, REQ13)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.models import Appeal, Student, ViolationRecord
from app.services.notification_service import notify_student

APPEAL_DEADLINE = dt.timedelta(days=7)


def submit_appeal(db: Session, student_id: int, violation_id: int, content: str, now: dt.datetime | None = None) -> Appeal:
    """제재 받은 학생이 이의 신청을 제출한다. (REQ08)"""
    now = now or dt.datetime.now()
    violation = db.query(ViolationRecord).filter(ViolationRecord.id == violation_id).first()
    if violation is None or violation.student_id != student_id:
        raise ValueError("해당 학생의 위반 이력이 아닙니다")

    appeal = Appeal(
        student_id=student_id,
        violation_id=violation_id,
        content=content,
        status="PENDING",
        submitted_at=now,
        deadline=now + APPEAL_DEADLINE,
    )
    db.add(appeal)
    db.flush()
    return appeal


def _auto_reject_if_overdue(db: Session, appeal: Appeal, now: dt.datetime) -> None:
    """처리 기한(7일) 초과 시 자동 반려 처리한다 (SC04 예외 흐름)."""
    if appeal.status == "PENDING" and now > appeal.deadline:
        appeal.status = "AUTO_REJECTED"
        appeal.decided_at = now
        appeal.decided_by = "SYSTEM"
        db.flush()


def list_appeals(db: Session, status: str | None = None, now: dt.datetime | None = None) -> list[Appeal]:
    """이의 신청 목록을 조회한다. 조회 시점에 기한 초과 PENDING 항목은 자동 반려 처리한다. (REQ09)"""
    now = now or dt.datetime.now()
    pending = db.query(Appeal).filter(Appeal.status == "PENDING").all()
    for appeal in pending:
        _auto_reject_if_overdue(db, appeal, now)

    query = db.query(Appeal)
    if status is not None:
        query = query.filter(Appeal.status == status)
    return query.order_by(Appeal.submitted_at).all()


class AppealAlreadyDecidedError(Exception):
    pass


def decide_appeal(db: Session, appeal_id: int, approve: bool, admin_username: str, now: dt.datetime | None = None) -> Appeal:
    """관리자가 이의 신청을 승인(제재 철회) 또는 반려(제재 유지) 처리한다. (REQ09)"""
    now = now or dt.datetime.now()
    appeal = db.query(Appeal).filter(Appeal.id == appeal_id).first()
    if appeal is None:
        raise ValueError("존재하지 않는 이의 신청입니다")

    _auto_reject_if_overdue(db, appeal, now)
    if appeal.status != "PENDING":
        raise AppealAlreadyDecidedError("이미 처리(또는 자동 반려)된 이의 신청입니다")

    appeal.status = "APPROVED" if approve else "REJECTED"
    appeal.decided_at = now
    appeal.decided_by = admin_username

    student = db.query(Student).filter(Student.id == appeal.student_id).first()
    if approve and student.status == "RESTRICTED":
        student.status = "ACTIVE"

    db.add(
        ViolationRecord(
            student_id=student.id,
            reservation_id=None,
            type="APPEAL_APPROVED" if approve else "APPEAL_REJECTED",
            reason="이의 신청 승인으로 제재 철회" if approve else "이의 신청 반려, 제재 유지",
            created_at=now,
            created_by=admin_username,
        )
    )

    notify_student(
        db,
        student,
        type_="APPEAL_RESULT",
        content="이의 신청이 승인되어 제재가 철회되었습니다." if approve else "이의 신청이 반려되어 제재가 유지됩니다.",
        now=now,
    )
    db.flush()
    return appeal
