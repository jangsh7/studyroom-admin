"""학교 학생정보 시스템 (외부 시스템) — mock.

컨텍스트 모델상 본 시스템과 분리된 외부 시스템이므로, 실제 연동 대신
학번 기반 학생 정보(이름, 재학 여부)를 제공하는 고정 데이터셋으로 시뮬레이션한다.
"""

from __future__ import annotations

_STUDENT_DIRECTORY = {
    "2021001111": {"name": "김민준", "enrolled": True},
    "2021002222": {"name": "이서연", "enrolled": True},
    "2022003333": {"name": "박지호", "enrolled": True},
    "2022004444": {"name": "최수아", "enrolled": True},
    "2023005555": {"name": "정도윤", "enrolled": True},
    "2019009999": {"name": "졸업생", "enrolled": False},
}


def lookup_student(student_no: str) -> dict | None:
    """학번으로 학교 학생정보 시스템에서 이름/재학여부를 조회한다."""
    return _STUDENT_DIRECTORY.get(student_no)


def known_student_numbers() -> list[str]:
    """시드/테스트 용도로 mock 디렉터리에 등록된 학번 목록을 반환한다."""
    return list(_STUDENT_DIRECTORY.keys())
