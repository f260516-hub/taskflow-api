"""FastAPI application factory."""

from fastapi import FastAPI

from app import __version__
from app.database import Base, engine
from app.routers import auth, projects, tasks


def create_app() -> FastAPI:
    app = FastAPI(
        title="TaskFlow API",
        version=__version__,
        description="Task and project management backend with JWT auth.",
    )
    app.include_router(auth.router)
    app.include_router(projects.router)
    app.include_router(tasks.router)

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    return app


Base.metadata.create_all(bind=engine)
app = create_app()
