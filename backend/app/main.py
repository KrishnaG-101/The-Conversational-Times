from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import BACKEND_DIR, get_settings
from app.models import HealthResponse
from app.routers import articles, chat


FRONTEND_DIST_DIR = BACKEND_DIR.parent / "frontend" / "dist"


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    application = FastAPI(title=settings.app_name, version="1.0.0")

    allowed_origins = [
        origin.strip()
        for origin in settings.cors_origins.split(",")
        if origin.strip()
    ]

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_origin_regex=r"https://.*\.(onrender\.com|embarko\.app)$",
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

    # Serve built Vite SPA when deployed as a single web service (e.g. Render).
    if FRONTEND_DIST_DIR.is_dir() and (FRONTEND_DIST_DIR / "index.html").is_file():
        assets_dir = FRONTEND_DIST_DIR / "assets"
        if assets_dir.is_dir():
            application.mount(
                "/assets",
                StaticFiles(directory=str(assets_dir)),
                name="frontend-assets",
            )

        @application.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str) -> FileResponse:
            candidate = (FRONTEND_DIST_DIR / full_path).resolve()
            if (
                full_path
                and candidate.is_file()
                and FRONTEND_DIST_DIR.resolve() in candidate.parents
            ):
                return FileResponse(str(candidate))
            return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))

    return application


app = create_app()
