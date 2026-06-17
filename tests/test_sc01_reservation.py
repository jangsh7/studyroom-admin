"""SC01: 관리자 예약·이용 현황 조회 — REQ01, REQ02, REQ12."""

import datetime as dt
import time

from app.services import reservation_service
from tests.conftest import make_reservation


def test_req01_list_reservations_by_date_and_room(db, student, room):
    """REQ01: 날짜/룸별 예약 현황(예약자, 시간, 체크인 여부)을 조회할 수 있어야 한다."""
    today = dt.date.today()
    make_reservation(db, student, room, dt.datetime.combine(today, dt.time(10, 0)))

    results = reservation_service.list_reservations(db, today, room.id)

    assert len(results) == 1
    assert results[0].student.name == "김민준"
    assert results[0].checked_in is False


def test_sc01_exception_no_reservation_for_date(db, room):
    """SC01 예외 흐름: 해당 날짜 예약 없음 → 빈 목록('예약 없음' 처리는 화면 책임)."""
    results = reservation_service.list_reservations(db, dt.date.today(), room.id)
    assert results == []


def test_req02_checkin_is_recorded(db, student, room):
    """REQ02: 시스템은 각 예약에 대해 학생의 실제 체크인 여부를 기록해야 한다."""
    reservation = make_reservation(db, student, room, dt.datetime.now())

    updated = reservation_service.check_in(db, reservation.id)

    assert updated.checked_in is True
    assert updated.checked_in_at is not None


def test_req12_reservation_query_responds_within_3_seconds(db, student, room):
    """REQ12: 예약 현황 조회 응답은 3초 이내여야 한다."""
    today = dt.date.today()
    for hour in range(8, 20):
        make_reservation(db, student, room, dt.datetime.combine(today, dt.time(hour, 0)))

    start = time.monotonic()
    reservation_service.list_reservations(db, today, room.id)
    elapsed = time.monotonic() - start

    assert elapsed < 3.0
