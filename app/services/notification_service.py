"""알림 모듈 — REQ07(경고/제재 처리 시 알림 발송), REQ11(1분 이내 발송)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.external.notification_mock import send_to_student
from app.models import NotificationLog, Student


def notify_student(db: Session, student: Student, type_: str, content: str, now: dt.datetime | None = None) -> NotificationLog:
    now = now or dt.datetime.now()
    send_to_student(student.student_no, content, now=now)
    log = NotificationLog(student_id=student.id, type=type_, content=content, sent_at=now)
    db.add(log)
    db.flush()
    return log
