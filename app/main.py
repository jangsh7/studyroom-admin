from __future__ import annotations

import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from app.database import init_db
from app.scheduler import start_scheduler, stop_scheduler
from app.web.routes_auth import router as auth_router
from app.web.routes_dashboard import router as dashboard_router
from app.web.routes_student import router as student_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="스터디룸 예약·이용 관리 시스템", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=secrets.token_hex(32))

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(student_router)


@app.get("/")
def root():
    return RedirectResponse(url="/dashboard")
