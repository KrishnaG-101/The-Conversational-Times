from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.models import HealthResponse
from app.routers import articles, chat


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    application = FastAPI(title=settings.app_name, version="1.0.0")

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(articles.router)
    application.include_router(chat.router)

    @application.get("/api/health", response_model=HealthResponse, tags=["system"])
    def health() -> HealthResponse:
        current_settings = get_settings()
        has_fallback = (
            current_settings.is_backup_gemini_configured
            or current_settings.is_fallback_configured
        )
        return HealthResponse(
            status="ok",
            gemini_configured=current_settings.is_gemini_configured,
            model=current_settings.effective_gemini_model,
            fallback_configured=has_fallback,
            fallback_model=(
                current_settings.effective_fallback_model
                if current_settings.is_fallback_configured
                else (
                    current_settings.effective_gemini_model
                    if current_settings.is_backup_gemini_configured
                    else None
                )
            ),
        )

    return application


app = create_app()
