"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.consent import router as consent_router
from app.api.demo import router as demo_router
from app.api.discussions import router as discussions_router
from app.api.health import router as health_router
from app.api.projects import router as projects_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(projects_router)
api_router.include_router(consent_router)
api_router.include_router(discussions_router)
api_router.include_router(demo_router)
