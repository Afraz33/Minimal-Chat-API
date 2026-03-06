from fastapi import APIRouter

from routes import chat_routes, image_routes, summarization_routes

api_router = APIRouter()

api_router.include_router(chat_routes.router)
api_router.include_router(image_routes.router)
api_router.include_router(summarization_routes.router)
