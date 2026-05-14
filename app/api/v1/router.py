from fastapi import APIRouter
from app.api.v1.endpoints import chat, stats

api_router = APIRouter()

api_router.include_router(chat.router,  tags=["Chat"])
api_router.include_router(stats.router, prefix="/stats", tags=["Stats & Cost Tracking"])