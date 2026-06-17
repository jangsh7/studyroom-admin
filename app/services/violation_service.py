"""SC03: 반복 위반자 이용 제한 (REQ05, REQ06, REQ07, REQ13)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.models import Student, ViolationRecord
from app.services.notification_service import notify_student

RESTRICTION_THRESHOLD = 3


def list_students_with_violations(db: Session) -> list[dict]:
    """위반 이력이 1건 이상 있는 학생 목록을 누적 경고 횟수와 함께 조회한다."""
    students = (
        db.query(Student)
        .join(ViolationRecord, ViolationRecord.student_id == Student.id)
        .distinct()
        .order_by(Student.name)
        .all()
    )
    result = []
    for student in students:
        warning_count = (
            db.query(ViolationRecord)
            .filter(ViolationRecord.student_id == student.id, ViolationRecord.type == "NOSHOW_WARNING")
            .count()
        )
        result.append({"student": student, "warning_count": warning_count})
    return result


def list_violations(db: Session, student_id: int) -> list[ViolationRecord]:
    """학생별 위반(경고) 이력을 조회한다. (REQ05)"""
    return (
        db.query(ViolationRecord)
        .filter(ViolationRecord.student_id == student_id)
        .order_by(ViolationRecord.created_at)
        .all()
    )


class AlreadyRestrictedError(Exception):
    pass


class InsufficientViolationsError(Exception):
    pass


def apply_restriction(db: Session, student_id: int, admin_username: str, now: dt.datetime | None = None) -> ViolationRecord:
    """누적 위반 횟수 3회 이상인 학생에게 이용 제한을 적용한다. (REQ06)

    이미 이용 제한 상태인 학생에게 중복 적용을 시도하면 예외를 발생시킨다 (SC03 예외 흐름).
    """
    now = now or dt.datetime.now()
    student = db.query(Student).filter(Student.id == student_id).first()
    if student is None:
        raise ValueError("존재하지 않는 학생입니다")
    if student.status == "RESTRICTED":
        raise AlreadyRestrictedError("이미 이용 제한 상태입니다 — 중복 적용 불가")

    violation_count = (
        db.query(ViolationRecord)
        .filter(ViolationRecord.student_id == student_id, ViolationRecord.type == "NOSHOW_WARNING")
        .count()
    )
    if violation_count < RESTRICTION_THRESHOLD:
        raise InsufficientViolationsError(f"위반 누적 {violation_count}회 — 제한 적용 기준({RESTRICTION_THRESHOLD}회) 미달")

    student.status = "RESTRICTED"

    record = ViolationRecord(
        student_id=student.id,
        reservation_id=None,
        type="RESTRICTION",
        reason=f"반복 위반(누적 {violation_count}회)으로 이용 제한 적용",
        created_at=now,
        created_by=admin_username,
    )
    db.add(record)
    db.flush()

    notify_student(
        db,
        student,
        type_="RESTRICTION",
        content="반복적인 위반으로 스터디룸 이용이 제한되었습니다.",
        now=now,
    )
    return record
