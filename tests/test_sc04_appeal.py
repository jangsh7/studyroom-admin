"""SC04: 이의 신청 처리 — REQ08, REQ09, REQ13."""

import datetime as dt

import pytest

from app.models import NotificationLog, ViolationRecord
from app.services import appeal_service


@pytest.fixture()
def violation(db, student):
    v = ViolationRecord(
        student_id=student.id,
        reservation_id=None,
        type="RESTRICTION",
        reason="반복 위반(누적 3회)으로 이용 제한 적용",
        created_at=dt.datetime(2026, 6, 1, 9, 0, 0),
        created_by="admin",
    )
    db.add(v)
    db.flush()
    student.status = "RESTRICTED"
    return v


def test_req08_student_submits_appeal(db, student, violation):
    """REQ08: 학생은 자신에게 적용된 경고/제재에 대해 이의 신청을 할 수 있어야 한다."""
    now = dt.datetime(2026, 6, 2, 9, 0, 0)
    appeal = appeal_service.submit_appeal(db, student.id, violation.id, "착오로 제재되었습니다", now=now)

    assert appeal.status == "PENDING"
    assert appeal.deadline == now + dt.timedelta(days=7)


def test_req09_admin_approves_appeal_lifts_restriction(db, student, violation):
    """REQ09: 관리자는 이의 신청을 승인(제재 철회)할 수 있다."""
    now = dt.datetime(2026, 6, 2, 9, 0, 0)
    appeal = appeal_service.submit_appeal(db, student.id, violation.id, "착오 제재", now=now)

    decided = appeal_service.decide_appeal(db, appeal.id, approve=True, admin_username="admin", now=now)

    assert decided.status == "APPROVED"
    assert student.status == "ACTIVE"
    notes = db.query(NotificationLog).filter(NotificationLog.student_id == student.id, NotificationLog.type == "APPEAL_RESULT").all()
    assert len(notes) == 1


def test_req09_admin_rejects_appeal_keeps_restriction(db, student, violation):
    """REQ09: 관리자는 이의 신청을 반려(제재 유지)할 수 있다."""
    now = dt.datetime(2026, 6, 2, 9, 0, 0)
    appeal = appeal_service.submit_appeal(db, student.id, violation.id, "착오 제재", now=now)

    decided = appeal_service.decide_appeal(db, appeal.id, approve=False, admin_username="admin", now=now)

    assert decided.status == "REJECTED"
    assert student.status == "RESTRICTED"


def test_sc04_exception_auto_reject_after_7_days(db, student, violation):
    """SC04 예외 흐름: 처리 기한(7일) 초과 시 자동 반려 처리."""
    submitted = dt.datetime(2026, 6, 2, 9, 0, 0)
    appeal = appeal_service.submit_appeal(db, student.id, violation.id, "착오 제재", now=submitted)

    overdue = submitted + dt.timedelta(days=7, minutes=1)
    results = appeal_service.list_appeals(db, now=overdue)

    decided = next(a for a in results if a.id == appeal.id)
    assert decided.status == "AUTO_REJECTED"
    assert decided.decided_by == "SYSTEM"


def test_req13_appeal_decision_audit_trail(db, student, violation):
    """REQ13: 이의 처리 결과도 수행자·시각·내용을 포함해 기록되어야 한다."""
    now = dt.datetime(2026, 6, 2, 9, 0, 0)
    appeal = appeal_service.submit_appeal(db, student.id, violation.id, "착오 제재", now=now)

    decided = appeal_service.decide_appeal(db, appeal.id, approve=True, admin_username="admin", now=now)

    assert decided.decided_by == "admin"
    assert decided.decided_at == now
