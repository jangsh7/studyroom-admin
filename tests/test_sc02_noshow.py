"""SC02: 노쇼 감지 및 경고 처리 — REQ03, REQ04, REQ05, REQ07, REQ11."""

import datetime as dt

from app.models import NotificationLog, ViolationRecord
from app.services import noshow_service, reservation_service
from tests.conftest import make_reservation


def test_req03_noshow_auto_classified_after_15_minutes(db, student, room):
    """REQ03: 예약 시작 시각으로부터 15분 내 미체크인 시 노쇼로 자동 분류해야 한다."""
    start = dt.datetime(2026, 6, 1, 9, 0, 0)
    reservation = make_reservation(db, student, room, start)

    before_threshold = start + dt.timedelta(minutes=14)
    noshow_service.detect_noshow(db, now=before_threshold)
    db.refresh(reservation)
    assert reservation.status == "NORMAL"  # 아직 15분 미경과

    after_threshold = start + dt.timedelta(minutes=15, seconds=1)
    detected = noshow_service.detect_noshow(db, now=after_threshold)
    db.refresh(reservation)

    assert reservation.status == "NOSHOW"
    assert reservation in detected


def test_req11_noshow_detected_within_1_minute_of_threshold(db, student, room):
    """REQ11: 노쇼 감지 알림은 기준 시각(시작+15분) 기준 1분 이내에 발송되어야 한다.

    20초 주기 스케줄러를 가정해, 기준 시각 직후 첫 polling 시점(<=1분)에 감지되는지 검증한다.
    """
    start = dt.datetime(2026, 6, 1, 9, 0, 0)
    reservation = make_reservation(db, student, room, start)
    threshold_moment = start + dt.timedelta(minutes=15)

    detect_time = threshold_moment + dt.timedelta(seconds=20)  # 스케줄러 주기만큼 지난 시점
    noshow_service.detect_noshow(db, now=detect_time)
    db.refresh(reservation)

    assert reservation.status == "NOSHOW"
    assert reservation.noshow_detected_at - threshold_moment <= dt.timedelta(minutes=1)


def test_req04_05_07_admin_warns_noshow_student(db, student, room):
    """REQ04(경고 발송) → REQ05(위반 이력 누적) → REQ07(학생 알림 발송)."""
    start = dt.datetime(2026, 6, 1, 9, 0, 0)
    reservation = make_reservation(db, student, room, start)
    noshow_service.detect_noshow(db, now=start + dt.timedelta(minutes=16))

    record = noshow_service.warn_noshow(db, reservation.id, admin_username="admin", now=start + dt.timedelta(minutes=17))

    assert record.type == "NOSHOW_WARNING"
    assert record.created_by == "admin"
    violations = db.query(ViolationRecord).filter(ViolationRecord.student_id == student.id).all()
    assert len(violations) == 1
    notifications = db.query(NotificationLog).filter(NotificationLog.student_id == student.id).all()
    assert len(notifications) == 1


def test_sc02_exception_checkin_before_warning_cancels_noshow(db, student, room):
    """SC02 예외 흐름: 관리자 발송 전 학생 체크인 → 노쇼 분류 취소."""
    start = dt.datetime(2026, 6, 1, 9, 0, 0)
    reservation = make_reservation(db, student, room, start)
    noshow_service.detect_noshow(db, now=start + dt.timedelta(minutes=16))
    db.refresh(reservation)
    assert reservation.status == "NOSHOW"

    reservation_service.check_in(db, reservation.id, now=start + dt.timedelta(minutes=18))
    db.refresh(reservation)

    assert reservation.status == "NORMAL"
    assert reservation.checked_in is True
