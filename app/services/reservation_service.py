"""SC01: 관리자 예약·이용 현황 조회 (REQ01, REQ02)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.models import Reservation


def list_reservations(db: Session, date: dt.date, room_id: int | None = None) -> list[Reservation]:
    """날짜/룸별 예약 현황(예약자, 시간, 체크인 여부)을 조회한다. (REQ01)

    해당 날짜에 예약이 없으면 빈 리스트를 반환한다 — 호출부(웹/테스트)에서 '예약 없음' 처리.
    """
    day_start = dt.datetime.combine(date, dt.time.min)
    day_end = dt.datetime.combine(date, dt.time.max)
    query = db.query(Reservation).filter(
        Reservation.start_time >= day_start,
        Reservation.start_time <= day_end,
    )
    if room_id is not None:
        query = query.filter(Reservation.room_id == room_id)
    return query.order_by(Reservation.start_time).all()


class AlreadyCheckedInError(Exception):
    pass


def check_in(db: Session, reservation_id: int, now: dt.datetime | None = None) -> Reservation:
    """학생의 실제 체크인 여부를 기록한다. (REQ02)

    SC02 예외 흐름: 노쇼로 분류되었지만 관리자가 아직 경고를 발송하지 않은 상태에서
    체크인하면 노쇼 분류를 취소(NORMAL로 복귀)한다.
    """
    now = now or dt.datetime.now()
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if reservation is None:
        raise ValueError("존재하지 않는 예약입니다")
    if reservation.checked_in:
        raise AlreadyCheckedInError("이미 체크인된 예약입니다")

    reservation.checked_in = True
    reservation.checked_in_at = now
    if reservation.status == "NOSHOW" and not reservation.warned:
        reservation.status = "NORMAL"
        reservation.noshow_detected_at = None
    db.flush()
    return reservation
