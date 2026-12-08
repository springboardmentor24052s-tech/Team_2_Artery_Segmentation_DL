import os
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(
    os.environ.get("ARTERY_DATA_DIR") or BACKEND_DIR / "data"
).resolve()
DATABASE_PATH = DATA_DIR / "artery_segmentation.db"
DATABASE_URL = os.environ.get("DATABASE_URL") or f"sqlite:///{DATABASE_PATH.as_posix()}"

if not DATABASE_URL.startswith("sqlite:"):
    raise RuntimeError("The local application requires a SQLite DATABASE_URL.")

UPLOADS_DIR = DATA_DIR / "uploads"
RESULTS_DIR = DATA_DIR / "results"

MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", 25 * 1024 * 1024))
ACCESS_TOKEN_MINUTES = int(os.environ.get("ACCESS_TOKEN_MINUTES", "15"))
REFRESH_TOKEN_DAYS = int(os.environ.get("REFRESH_TOKEN_DAYS", "30"))
JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")

FRONTEND_ORIGINS = tuple(
    origin.strip()
    for origin in os.environ.get(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
)

ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}
