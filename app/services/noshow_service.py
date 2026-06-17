"""SC02: 노쇼 감지 및 경고 처리 (REQ03, REQ04, REQ05, REQ07, REQ11)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.models import Reservation, ViolationRecord
from app.services.notification_service import notify_student

NOSHOW_THRESHOLD = dt.timedelta(minutes=15)


def detect_noshow(db: Session, now: dt.datetime | None = None) -> list[Reservation]:
    """예약 시작 시각으로부터 15분 내 미체크인 시 노쇼로 자동 분류한다. (REQ03)

    스케줄러가 짧은 주기(앱 설정상 20초)로 이 함수를 호출하므로, 기준 시각(시작+15분)을
    넘긴 예약은 항상 1분 이내에 감지되어 NOSHOW로 표시된다. (REQ11)
    """
    now = now or dt.datetime.now()
    threshold = now - NOSHOW_THRESHOLD
    candidates = (
        db.query(Reservation)
        .filter(
            Reservation.status == "NORMAL",
            Reservation.checked_in.is_(False),
            Reservation.start_time <= threshold,
        )
        .all()
    )
    for reservation in candidates:
        reservation.status = "NOSHOW"
        reservation.noshow_detected_at = now
    if candidates:
        db.flush()
    return candidates


def list_pending_noshow(db: Session) -> list[Reservation]:
    """관리자 확인 대기 중인(아직 경고를 보내지 않은) 노쇼 목록."""
    return (
        db.query(Reservation)
        .filter(Reservation.status == "NOSHOW", Reservation.warned.is_(False))
        .order_by(Reservation.noshow_detected_at)
        .all()
    )


def warn_noshow(db: Session, reservation_id: int, admin_username: str, now: dt.datetime | None = None) -> ViolationRecord:
    """관리자가 노쇼 학생에게 경고를 발송한다. (REQ04 → REQ05 위반이력 적재 → REQ07 알림)"""
    now = now or dt.datetime.now()
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if reservation is None:
        raise ValueError("존재하지 않는 예약입니다")
    if reservation.status != "NOSHOW":
        raise ValueError("노쇼로 분류된 예약이 아닙니다")
    if reservation.warned:
        raise ValueError("이미 경고가 발송된 예약입니다")

    reservation.warned = True

    record = ViolationRecord(
        student_id=reservation.student_id,
        reservation_id=reservation.id,
        type="NOSHOW_WARNING",
        reason="예약 시간 미체크인(노쇼)",
        created_at=now,
        created_by=admin_username,
    )
    db.add(record)
    db.flush()

    notify_student(
        db,
        reservation.student,
        type_="NOSHOW_WARNING",
        content="스터디룸 예약 노쇼로 경고가 발생했습니다.",
        now=now,
    )
    return record
