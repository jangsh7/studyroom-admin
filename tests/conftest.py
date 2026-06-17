from __future__ import annotations

import datetime as dt

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.auth import hash_password
from app.database import Base
from app.models import AdminUser, Reservation, Room, Student


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()


@pytest.fixture()
def admin(db):
    admin_user = AdminUser(username="admin", password_hash=hash_password("admin1234"))
    db.add(admin_user)
    db.flush()
    return admin_user


@pytest.fixture()
def room(db):
    r = Room(name="스터디룸 A")
    db.add(r)
    db.flush()
    return r


@pytest.fixture()
def student(db):
    s = Student(student_no="2021001111", name="김민준")
    db.add(s)
    db.flush()
    return s


@pytest.fixture()
def another_student(db):
    s = Student(student_no="2021002222", name="이서연")
    db.add(s)
    db.flush()
    return s


def make_reservation(db, student, room, start_time: dt.datetime, **kwargs) -> Reservation:
    r = Reservation(
        student_id=student.id,
        room_id=room.id,
        start_time=start_time,
        end_time=start_time + dt.timedelta(hours=1),
        **kwargs,
    )
    db.add(r)
    db.flush()
    return r
