"""학생 액터 API — UI 없음.

아키텍처(Presentation Layer = 관리자 웹 대시보드)와의 일관성을 위해 학생용 화면은
구현하지 않는다. 체크인/이의신청은 scripts/simulate_student.py 또는 테스트에서
이 API를 직접 호출해 시뮬레이션한다.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_session
from app.services import reservation_service
from app.services.appeal_service import submit_appeal

router = APIRouter(prefix="/student")


class CheckInRequest(BaseModel):
    reservation_id: int


@router.post("/checkin")
def student_checkin(payload: CheckInRequest, db: Session = Depends(get_session)):
    """REQ02: 학생의 실제 체크인 여부 기록."""
    try:
        reservation = reservation_service.check_in(db, payload.reservation_id)
    except (ValueError, reservation_service.AlreadyCheckedInError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()
    return {"reservation_id": reservation.id, "status": reservation.status, "checked_in": reservation.checked_in}


class AppealRequest(BaseModel):
    student_id: int
    violation_id: int
    content: str


@router.post("/appeals")
def student_submit_appeal(payload: AppealRequest, db: Session = Depends(get_session)):
    """REQ08: 학생의 이의 신청 제출."""
    try:
        appeal = submit_appeal(db, payload.student_id, payload.violation_id, payload.content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()
    return {"appeal_id": appeal.id, "status": appeal.status, "deadline": appeal.deadline.isoformat()}
