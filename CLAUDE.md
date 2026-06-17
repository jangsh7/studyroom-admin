# 개발 지침 — 스터디룸 예약·이용 관리 시스템

## 기본 원칙

- 구현 전에 반드시 requirements.md를 읽는다.
- requirements.md의 REQ01~REQ13, SC01~SC04 범위를 벗어나는 기능을 임의로 추가하지 않는다.
- 한 번에 모든 기능을 구현하지 말고 기능(모듈) 단위로 구현한다.
- 기능 구현 후 반드시 해당 REQ ID에 대응하는 테스트를 작성하고 통과를 확인한다.
- 테스트가 실패하면 요구사항을 바꾸지 말고 코드를 수정한다.
- 평가 기준은 "요구사항 정밀도"가 아니라 "제안발표(아키텍처/시나리오/요구사항) ↔ 구현의 일관성"이다.
  즉, 아키텍처 설계에 없는 계층/모듈(예: 학생용 웹 UI)을 새로 만들지 않는다.

## 기술 스택

- Python 3.11+, FastAPI, SQLite (SQLAlchemy)
- 스케줄러: APScheduler (노쇼 자동 감지 — REQ03, REQ11)
- 테스트: pytest
- 프론트엔드: 관리자 대시보드만 — Jinja2 템플릿 + 최소 JS/CSS (별도 SPA 프레임워크 도입하지 않음)

## 아키텍처 매핑 (임의 변경 금지)

| 레이어 | 구현 위치 |
|---|---|
| Presentation Layer (관리자 웹 대시보드) | `app/web/` (FastAPI 라우터 + Jinja2 템플릿) |
| Application Layer - 예약관리 모듈 (SC01) | `app/services/reservation_service.py` |
| Application Layer - 노쇼감지 모듈 (SC02) | `app/services/noshow_service.py` + `app/scheduler.py` |
| Application Layer - 위반/제재 모듈 (SC03) | `app/services/violation_service.py` |
| Application Layer - 이의처리 모듈 (SC04) | `app/services/appeal_service.py` |
| Application Layer - 알림 모듈 (REQ11) | `app/services/notification_service.py` (외부 알림 시스템 mock 호출) |
| Data Layer | `app/models.py` (예약/학생/위반이력/제재/이의신청 테이블), SQLite 파일 |
| 외부 시스템 mock | `app/external/student_info_mock.py`, `app/external/notification_mock.py` — 본 시스템 코드와 분리, "외부"임을 명확히 구분 |
| 학생 행동 시뮬레이션 (체크인, 이의신청) | UI 없이 `scripts/simulate_student.py` 또는 테스트 코드에서 직접 API 호출 |

## 작업 제한

- requirements.md에 없는 기능을 추가하지 않는다.
- 언어/프레임워크를 임의로 변경하지 않는다 (위 기술 스택 고정).
- 학생용 별도 웹 페이지/SPA를 만들지 않는다 (아키텍처 일관성 유지). 학생 관점 동작은 API 또는 스크립트로만 시연한다.
- 인증(REQ10)은 간단한 세션/토큰 기반 관리자 로그인으로 구현하되, 미인증 접근은 반드시 차단한다.
- 시간 의존 로직(REQ03 15분, REQ11 1분, SC04 7일)은 테스트에서 검증 가능하도록 시간 주입(현재 시각을 외부에서 주입/모킹 가능하게)을 허용한다.

## 작업 순서

1. requirements.md 전체 분석, plan.md에 파일 구조·기능 분해·테스트 계획 작성 (사용자 확인 후 진행)
2. 기능 단위 구현: 데이터 모델 → 예약관리(SC01) → 노쇼감지(SC02) → 위반/제재(SC03) → 이의처리(SC04) → 알림/외부 mock
3. 각 기능 구현 직후 해당 REQ ID 테스트 작성 및 실행
4. 전체 완료 후 REQ01~13 전체에 대해 요구사항 추적표(테스트 결과 매핑) 작성
