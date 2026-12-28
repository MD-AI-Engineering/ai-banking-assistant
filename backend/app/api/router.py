
"""Central API router for FinAssist AI."""

from fastapi import APIRouter

from backend.app.api.routes import assistant, health

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(assistant.router)
