import re
import uuid
import warnings
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.core.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    DATA_DIR,
    MAX_UPLOAD_BYTES,
    RESULTS_DIR,
    UPLOADS_DIR,
)


MAX_IMAGE_DIMENSION = 8192
MAX_IMAGE_PIXELS = 40_000_000


@dataclass(frozen=True)
class SavedImage:
    original_filename: str
    stored_filename: str
    storage_path: str
    absolute_path: Path
    file_format: str
    width: int
    height: int
    file_size: int


def _safe_filename(filename: str) -> str:
    base_name = Path(filename.replace("\\", "/")).name
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base_name).strip(" .")
    return (cleaned or "angiography-image")[:255]


def resolve_data_path(relative_path: str) -> Path:
    candidate = (DATA_DIR / relative_path).resolve()
    if not candidate.is_relative_to(DATA_DIR.resolve()):
        raise ValueError("Stored artifact path escapes the local data directory.")
    return candidate


async def store_uploaded_image(
    upload: UploadFile,
    user_id: str,
    case_id: int,
) -> SavedImage:
    original_filename = _safe_filename(upload.filename or "")
    extension = Path(original_filename).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PNG, JPG, and JPEG image uploads are supported.",
        )

    contents = await upload.read(MAX_UPLOAD_BYTES + 1)
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded image is empty.",
        )
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds the {MAX_UPLOAD_BYTES}-byte upload limit.",
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(contents)) as image:
                image_format = image.format
                width, height = image.size
                if width <= 0 or height <= 0:
                    raise ValueError("Image dimensions must be positive.")
                if (
                    width > MAX_IMAGE_DIMENSION
                    or height > MAX_IMAGE_DIMENSION
                    or width * height > MAX_IMAGE_PIXELS
                ):
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Image dimensions exceed the supported local limit.",
                    )
                image.verify()
            with Image.open(BytesIO(contents)) as decoded:
                decoded.load()
    except HTTPException:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
        ValueError,
    ) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is not a valid, decodable image.",
        ) from error

    if image_format not in {"PNG", "JPEG"}:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="The decoded image format must be PNG or JPEG.",
        )
    if (image_format == "PNG" and extension != ".png") or (
        image_format == "JPEG" and extension not in {".jpg", ".jpeg"}
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The filename extension does not match the decoded image format.",
        )

    file_format = "png" if image_format == "PNG" else "jpeg"
    stored_filename = f"{uuid.uuid4().hex}{extension}"
    relative_path = Path("uploads") / user_id / str(case_id) / stored_filename
    absolute_path = resolve_data_path(relative_path.as_posix())
    absolute_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = absolute_path.with_name(f"{absolute_path.name}.tmp")

    try:
        temporary_path.write_bytes(contents)
        temporary_path.replace(absolute_path)
    except OSError as error:
        temporary_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The uploaded image could not be stored locally.",
        ) from error

    return SavedImage(
        original_filename=original_filename,
        stored_filename=stored_filename,
        storage_path=relative_path.as_posix(),
        absolute_path=absolute_path,
        file_format=file_format,
        width=width,
        height=height,
        file_size=len(contents),
    )


def result_directory(user_id: str, case_id: int, analysis_id: int) -> Path:
    directory = (
        RESULTS_DIR / user_id / str(case_id) / str(analysis_id)
    ).resolve()
    if not directory.is_relative_to(DATA_DIR.resolve()):
        raise ValueError("Analysis result directory escapes the local data directory.")
    directory.mkdir(parents=True, exist_ok=True)
    return directory
