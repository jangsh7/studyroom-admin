# 스터디룸 예약·이용 관리 시스템 (관리자용)

광운대학교 스터디룸 예약 시스템 관리자(주제 2-2)를 위한 노쇼 감지·위반 관리·이의 처리 시스템.
요구사항/시나리오/아키텍처는 [requirements.md](./requirements.md), 개발 지침은 [CLAUDE.md](./CLAUDE.md) 참고.

## 실행 방법

```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt   # Windows
# source .venv/bin/activate && pip install -r requirements.txt  # macOS/Linux

./.venv/Scripts/python.exe scripts/seed_data.py     # 데모용 초기 데이터 시드 (admin/admin1234)
./.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000
```

브라우저에서 http://127.0.0.1:8000 접속 → admin / admin1234 로그인.

시드 데이터에는 예약 시작 후 20분이 지나 체크인하지 않은 예약이 포함되어 있어, 서버 시작 후
스케줄러(20초 주기)가 곧 이를 노쇼로 자동 분류한다 — `/noshow` 페이지에서 확인 가능.

## 테스트 방법

```bash
./.venv/Scripts/python.exe -m pytest -v
```

## 학생 행동 시뮬레이션

본 시스템의 아키텍처(Presentation Layer)는 관리자 웹 대시보드만 포함하므로, 학생용 화면은 만들지
않았다. 학생의 체크인/이의 신청은 서버 실행 중 별도 터미널에서 다음과 같이 시뮬레이션한다.

```bash
./.venv/Scripts/python.exe scripts/simulate_student.py checkin <reservation_id>
./.venv/Scripts/python.exe scripts/simulate_student.py appeal <student_id> <violation_id> "이의 내용"
```

## 기능 요약 및 요구사항 추적표

| 시나리오 | 설명 | 관련 REQ | 커버 테스트 |
|---|---|---|---|
| SC01 | 관리자 예약·이용 현황 조회 | REQ01, REQ02, REQ12 | `tests/test_sc01_reservation.py` |
| SC02 | 노쇼 감지 및 경고 처리 | REQ03, REQ04, REQ05, REQ07, REQ11 | `tests/test_sc02_noshow.py` |
| SC03 | 반복 위반자 이용 제한 | REQ05, REQ06, REQ07, REQ13 | `tests/test_sc03_violation.py` |
| SC04 | 이의 신청 처리 | REQ08, REQ09, REQ13 | `tests/test_sc04_appeal.py` |
| (비기능) | 관리자 인증 | REQ10 | `tests/test_req10_auth.py` |

| REQ ID | 내용 | 테스트 |
|---|---|---|
| REQ01 | 날짜/룸별 예약 현황 조회 | `test_req01_list_reservations_by_date_and_room` |
| REQ02 | 체크인 여부 기록 | `test_req02_checkin_is_recorded` |
| REQ03 | 15분 내 미체크인 시 노쇼 자동 분류 | `test_req03_noshow_auto_classified_after_15_minutes` |
| REQ04 | 관리자의 노쇼 경고 발송 | `test_req04_05_07_admin_warns_noshow_student` |
| REQ05 | 위반 이력 누적 관리 | `test_req04_05_07_admin_warns_noshow_student` |
| REQ06 | 누적 3회 이상 시 이용 제한 | `test_req06_restriction_applied_after_3_violations`, `test_req06_exception_insufficient_violations` |
| REQ07 | 경고/제재 시 학생 알림 발송 | `test_req04_05_07_admin_warns_noshow_student`, `test_req07_notification_sent_on_restriction` |
| REQ08 | 학생의 이의 신청 제출 | `test_req08_student_submits_appeal` |
| REQ09 | 관리자의 이의 신청 승인/반려 | `test_req09_admin_approves_appeal_lifts_restriction`, `test_req09_admin_rejects_appeal_keeps_restriction` |
| REQ10 | 인증된 관리자만 접근 가능 | `tests/test_req10_auth.py` 전체 |
| REQ11 | 노쇼 감지 1분 이내 처리 | `test_req11_noshow_detected_within_1_minute_of_threshold` |
| REQ12 | 예약 조회 3초 이내 응답 | `test_req12_reservation_query_responds_within_3_seconds` |
| REQ13 | 제재 행위 감사 이력(행위자/시각/내용) | `test_req13_audit_trail_includes_actor_time_content`, `test_req13_appeal_decision_audit_trail` |

예외 흐름 커버: `test_sc01_exception_no_reservation_for_date`,
`test_sc02_exception_checkin_before_warning_cancels_noshow`,
`test_sc03_exception_already_restricted`, `test_sc04_exception_auto_reject_after_7_days`.

## 디렉터리 구조

```
app/
├── main.py                # FastAPI 앱 진입점, 세션/스케줄러 wiring
├── database.py, models.py # Data Layer
├── auth.py                # REQ10 인증
├── scheduler.py           # REQ03/REQ11 노쇼 자동 감지 스케줄러
├── services/               # Application Layer (SC01~04, 알림)
├── external/                # 외부 시스템 mock (학교 학생정보, 알림 시스템)
└── web/                      # Presentation Layer (관리자 웹 대시보드)
scripts/                       # 시드 데이터, 학생 행동 시뮬레이션
tests/                          # REQ ID / SC 단위 pytest
```
