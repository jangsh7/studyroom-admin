"""REQ10: 관리자 기능은 인증된 관리자 계정만 접근 가능해야 한다."""

import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import database, main
from app.auth import hash_password
from app.models import AdminUser


@pytest.fixture()
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path}/test.db", connect_args={"check_same_thread": False})
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", TestSession)
    database.init_db()

    session = TestSession()
    session.add(AdminUser(username="admin", password_hash=hash_password("admin1234")))
    session.commit()
    session.close()

    # lifespan(startup) 이벤트를 트리거하지 않도록 context manager 없이 생성 —
    # 스케줄러가 patch되지 않은 원본 SessionLocal(실제 db 파일)을 사용하는 부작용 방지
    yield TestClient(main.app)


def test_dashboard_requires_authentication(client):
    """미인증 상태로 관리자 대시보드 접근 시 차단되어야 한다."""
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 401


def test_login_then_dashboard_accessible(client):
    """올바른 계정으로 로그인하면 관리자 기능에 접근할 수 있다."""
    login_resp = client.post("/login", data={"username": "admin", "password": "admin1234"}, follow_redirects=False)
    assert login_resp.status_code == 303

    dashboard_resp = client.get("/dashboard")
    assert dashboard_resp.status_code == 200


def test_login_rejects_wrong_password(client):
    response = client.post("/login", data={"username": "admin", "password": "wrong"}, follow_redirects=False)
    assert response.status_code == 401
