"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1 import analytics, auth, evaluation, graph, manuals, multimodal, tickets


api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(tickets.router)
api_v1_router.include_router(manuals.router)
api_v1_router.include_router(graph.router)
api_v1_router.include_router(evaluation.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(multimodal.router)
