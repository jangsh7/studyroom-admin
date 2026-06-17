"""알림 시스템 (외부 시스템) — mock.

컨텍스트 모델상 본 시스템은 알림 시스템에 발송을 '요청'할 뿐, 실제 학생에게
전달하는 주체는 외부 알림 시스템이다. 여기서는 외부 시스템의 수신함을 파일로
시뮬레이션한다 (본 시스템의 NotificationLog 테이블과는 별개 — 그건 우리 시스템이
"요청을 보냈다"는 기록이고, 이 파일은 외부 시스템이 "학생에게 전달했다"는 기록이다).
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

_INBOX_PATH = Path(__file__).resolve().parent.parent.parent / "external_notification_inbox.jsonl"


def send_to_student(student_no: str, message: str, now: dt.datetime | None = None) -> bool:
    """외부 알림 시스템에 학생 알림 발송을 요청한다. 항상 성공한다고 가정(mock)."""
    now = now or dt.datetime.now()
    entry = {"student_no": student_no, "message": message, "delivered_at": now.isoformat()}
    with _INBOX_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return True
