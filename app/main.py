from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api import api_router
from app.config import get_settings
from app.database import init_db
from app.middleware.error_handler import register_error_handlers
from app.services.auth import get_current_user_from_cookie
from app.database import get_db

logging.basicConfig(
    level=logging.DEBUG if get_settings().debug else logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await _seed_admin()
    yield


async def _seed_admin():
    from sqlalchemy import select
    from app.database import async_session_factory
    from app.models.user import User, UserRole
    from app.utils.security import hash_password

    async with async_session_factory() as session:
        result = await session.execute(select(User).where(User.role == UserRole.ADMIN))
        if not result.scalar_one_or_none():
            admin = User(
                email="admin@banglacapital.com",
                hashed_password=hash_password("Admin123!"),
                full_name="System Admin",
                role=UserRole.ADMIN,
                is_active=True,
                is_verified=True,
                is_approved=True,
            )
            session.add(admin)
            await session.commit()
            logging.getLogger("bangla_capital").info("Default admin seeded: admin@banglacapital.com / Admin123!")


app = FastAPI(
    title=settings.app_name,
    description=settings.app_description,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.debug else None,
    redoc_url="/api/redoc" if settings.debug else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

app.include_router(api_router)

_BASE = Path(__file__).parent
app.mount("/static", StaticFiles(directory=_BASE / "static"), name="static")
templates = Jinja2Templates(directory=_BASE / "templates")


def _ctx(request: Request, **extra) -> dict:
    return {"request": request, "settings": settings, **extra}


@app.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    return templates.TemplateResponse("landing.html", _ctx(request))


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("auth/login.html", _ctx(request))


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("auth/register.html", _ctx(request))


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_redirect(request: Request):
    return templates.TemplateResponse("dashboard/index.html", _ctx(request))


@app.get("/health")
async def health():
    return {"status": "healthy", "app": settings.app_name}
