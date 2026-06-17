"""데모/테스트용 초기 데이터 시드.

관리자 계정 1개, 룸 2개, 학교 학생정보 시스템(mock)에 등록된 학생들, 그리고
'지금 기준으로 이미 노쇼로 감지될' 과거 예약을 포함한 예약 데이터를 생성한다.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.auth import hash_password
from app.database import SessionLocal, init_db
from app.external.student_info_mock import known_student_numbers, lookup_student
from app.models import AdminUser, Reservation, Room, Student, ViolationRecord


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(AdminUser).count() == 0:
            db.add(AdminUser(username="admin", password_hash=hash_password("admin1234")))

        rooms = {}
        for name in ["스터디룸 A", "스터디룸 B"]:
            room = db.query(Room).filter(Room.name == name).first()
            if room is None:
                room = Room(name=name)
                db.add(room)
                db.flush()
            rooms[name] = room

        students = {}
        for student_no in known_student_numbers():
            info = lookup_student(student_no)
            if not info["enrolled"]:
                continue
            student = db.query(Student).filter(Student.student_no == student_no).first()
            if student is None:
                student = Student(student_no=student_no, name=info["name"])
                db.add(student)
                db.flush()
            students[student_no] = student

        db.flush()

        if db.query(Reservation).count() == 0:
            now = dt.datetime.now()
            student_list = list(students.values())
            # 노쇼 데모용: 기준 시각(시작+15분)을 막 넘긴 예약 → 서버 기동 직후 감지, REQ11 시연
            db.add(
                Reservation(
                    student_id=student_list[0].id,
                    room_id=rooms["스터디룸 A"].id,
                    start_time=now - dt.timedelta(minutes=15, seconds=30),
                    end_time=now + dt.timedelta(minutes=44, seconds=30),
                )
            )
            # 정상 체크인 예약
            db.add(
                Reservation(
                    student_id=student_list[1].id,
                    room_id=rooms["스터디룸 A"].id,
                    start_time=now - dt.timedelta(minutes=10),
                    end_time=now + dt.timedelta(minutes=50),
                    checked_in=True,
                    checked_in_at=now - dt.timedelta(minutes=9),
                )
            )
            # 앞으로 시작할 예약 (아직 노쇼 판단 대상 아님)
            db.add(
                Reservation(
                    student_id=student_list[2].id,
                    room_id=rooms["스터디룸 B"].id,
                    start_time=now + dt.timedelta(hours=1),
                    end_time=now + dt.timedelta(hours=2),
                )
            )

        db.flush()

        if db.query(ViolationRecord).count() == 0:
            # 김민준이 이미 노쇼 경고 2회 누적된 상태로 시작 → /noshow에서 경고 1회만 더 발송하면
            # 3회가 되어 직접 "이용 제한" 적용을 시연할 수 있음
            kim = students["2021001111"]
            for days_ago in (10, 5):
                db.add(
                    ViolationRecord(
                        student_id=kim.id,
                        reservation_id=None,
                        type="NOSHOW_WARNING",
                        reason="노쇼 경고",
                        created_at=dt.datetime.now() - dt.timedelta(days=days_ago),
                        created_by="admin",
                    )
                )

        db.commit()
        print("Seed 완료: admin/admin1234 로 로그인하세요.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
