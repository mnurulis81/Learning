from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.deals import router as deals_router
from app.api.applications import router as applications_router
from app.api.documents import router as documents_router
from app.api.portfolio import router as portfolio_router
from app.api.contact import router as contact_router
from app.api.admin import router as admin_router
from app.api.public import router as public_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(deals_router)
api_router.include_router(applications_router)
api_router.include_router(documents_router)
api_router.include_router(portfolio_router)
api_router.include_router(contact_router)
api_router.include_router(admin_router)
api_router.include_router(public_router)
