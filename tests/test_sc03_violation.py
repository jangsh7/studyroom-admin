"""SC03: 반복 위반자 이용 제한 — REQ05, REQ06, REQ07, REQ13."""

import datetime as dt

import pytest

from app.models import NotificationLog
from app.services import violation_service
from app.services.noshow_service import warn_noshow, detect_noshow
from tests.conftest import make_reservation


def _accumulate_warnings(db, student, room, count: int, now: dt.datetime):
    for i in range(count):
        start = now + dt.timedelta(days=-i, hours=-1)
        reservation = make_reservation(db, student, room, start)
        detect_noshow(db, now=start + dt.timedelta(minutes=16))
        warn_noshow(db, reservation.id, admin_username="admin", now=start + dt.timedelta(minutes=17))


def test_req06_restriction_applied_after_3_violations(db, student, room):
    """REQ06: 누적 위반 횟수 3회 이상인 학생에게 이용 제한을 적용할 수 있어야 한다."""
    now = dt.datetime(2026, 6, 10, 9, 0, 0)
    _accumulate_warnings(db, student, room, 3, now)

    record = violation_service.apply_restriction(db, student.id, admin_username="admin", now=now)

    assert record.type == "RESTRICTION"
    assert student.status == "RESTRICTED"


def test_req06_exception_insufficient_violations(db, student, room):
    """기준(3회) 미달 시 이용 제한을 적용할 수 없다."""
    now = dt.datetime(2026, 6, 10, 9, 0, 0)
    _accumulate_warnings(db, student, room, 2, now)

    with pytest.raises(violation_service.InsufficientViolationsError):
        violation_service.apply_restriction(db, student.id, admin_username="admin", now=now)


def test_sc03_exception_already_restricted(db, student, room):
    """SC03 예외 흐름: 대상 학생이 이미 이용 제한 상태 → 중복 적용 불가."""
    now = dt.datetime(2026, 6, 10, 9, 0, 0)
    _accumulate_warnings(db, student, room, 3, now)
    violation_service.apply_restriction(db, student.id, admin_username="admin", now=now)

    with pytest.raises(violation_service.AlreadyRestrictedError):
        violation_service.apply_restriction(db, student.id, admin_username="admin", now=now)


def test_req07_notification_sent_on_restriction(db, student, room):
    """REQ07: 제재 처리 시 학생에게 알림이 발송되어야 한다."""
    now = dt.datetime(2026, 6, 10, 9, 0, 0)
    _accumulate_warnings(db, student, room, 3, now)
    violation_service.apply_restriction(db, student.id, admin_username="admin", now=now)

    notifications = db.query(NotificationLog).filter(NotificationLog.student_id == student.id, NotificationLog.type == "RESTRICTION").all()
    assert len(notifications) == 1


def test_req13_audit_trail_includes_actor_time_content(db, student, room):
    """REQ13: 관리자의 모든 제재 행위는 수행자·시각·내용을 포함한 이력으로 기록되어야 한다."""
    now = dt.datetime(2026, 6, 10, 9, 0, 0)
    _accumulate_warnings(db, student, room, 3, now)

    record = violation_service.apply_restriction(db, student.id, admin_username="admin", now=now)

    assert record.created_by == "admin"  # 수행자
    assert record.created_at == now  # 시각
    assert record.reason  # 내용
