"""학생 행동 시뮬레이션 CLI.

아키텍처상 학생용 웹 화면이 없으므로, 체크인/이의신청 행동을 이 스크립트로 시연한다.

사용법:
  python scripts/simulate_student.py checkin <reservation_id>
  python scripts/simulate_student.py appeal <student_id> <violation_id> "이의 내용"
"""

from __future__ import annotations

import sys

import httpx

BASE_URL = "http://127.0.0.1:8000"


def checkin(reservation_id: int) -> None:
    resp = httpx.post(f"{BASE_URL}/student/checkin", json={"reservation_id": reservation_id})
    print(resp.status_code, resp.json())


def appeal(student_id: int, violation_id: int, content: str) -> None:
    resp = httpx.post(
        f"{BASE_URL}/student/appeals",
        json={"student_id": student_id, "violation_id": violation_id, "content": content},
    )
    print(resp.status_code, resp.json())


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        return
    action = sys.argv[1]
    if action == "checkin":
        checkin(int(sys.argv[2]))
    elif action == "appeal":
        appeal(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
