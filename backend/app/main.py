import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import (
    DATA_DIR,
    FRONTEND_ORIGINS,
    JWT_SECRET_KEY,
    RESULTS_DIR,
    UPLOADS_DIR,
)
from app.db.init import initialize_database
from app.db.session import engine
from app.routes.auth import router as auth_router
from app.routes.analyses import router as analyses_router
from app.routes.cases import router as cases_router
from app.routes.dashboard import router as dashboard_router
from app.routes.images import router as images_router
from app.routes.users import router as users_router


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if len(JWT_SECRET_KEY.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must contain at least 32 characters. "
            "Set a local random secret in backend/.env before startup."
        )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    initialize_database()
    logger.info("Local SQLite database initialized at %s", DATA_DIR)
    yield
    engine.dispose()


app = FastAPI(
    title="ArteryAI Local Backend",
    description="Local authentication, case management, and ML analysis API.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(FRONTEND_ORIGINS),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(cases_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(images_router, prefix="/api/v1")
app.include_router(analyses_router, prefix="/api/v1")


@app.get("/", tags=["Health"])
def root():
    return {"message": "ArteryAI local backend is running", "status": "ok"}


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}


@app.get("/api/v1/health/ready", tags=["Health"])
def readiness_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        logger.exception("Local database readiness check failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The local database is unavailable.",
        ) from error
    return {"status": "ready", "database": "connected"}
