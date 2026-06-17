"""REQ03/REQ11: 노쇼 자동 감지 백그라운드 스케줄러.

20초 주기로 detect_noshow를 실행해, 예약시작+15분 기준 시각을 넘긴 예약이
항상 1분 이내(REQ11)에 NOSHOW로 분류(REQ03)되도록 한다.
"""

from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.database import SessionLocal
from app.services.noshow_service import detect_noshow

logger = logging.getLogger(__name__)

SCHEDULER_INTERVAL_SECONDS = 20

_scheduler = BackgroundScheduler()


def _run_noshow_detection() -> None:
    db = SessionLocal()
    try:
        detected = detect_noshow(db)
        db.commit()
        if detected:
            print(f"[스케줄러] 노쇼 감지: {len(detected)}건 → NOSHOW 분류됨", flush=True)
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    if not _scheduler.running:
        _scheduler.add_job(_run_noshow_detection, "interval", seconds=SCHEDULER_INTERVAL_SECONDS, id="noshow_detection")
        _scheduler.start()
    return _scheduler


def stop_scheduler() -> None:
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
