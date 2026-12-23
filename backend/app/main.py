from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, engine
from app.modules.research_engine import models  # noqa: F401  (registers tables)
from app.modules.research_engine.router import router as research_router


def create_app() -> FastAPI:
    app = FastAPI(title="ResearchAI", version="0.1.0")
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins,
        allow_methods=["*"], allow_headers=["*"],
    )
    Base.metadata.create_all(bind=engine)  # dev convenience; prod uses migrations/

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.include_router(research_router, prefix="/api/v1/research", tags=["research-engine"])
    return app


app = create_app()
