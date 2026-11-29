import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import DATA_DIR
from app.core.dependencies import get_current_user
from app.db.models import UploadedImage, User
from app.db.session import get_db
from app.schemas import ImageResponse
from app.services.file_storage import resolve_data_path, store_uploaded_image
from app.services.ownership import get_owned_case


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sql/cases", tags=["Local Images"])


def _image_response(image: UploadedImage) -> dict:
    return {
        "image_id": image.id,
        "case_id": image.case_id,
        "original_filename": image.original_filename,
        "stored_filename": image.stored_filename,
        "storage_path": image.storage_path,
        "file_format": image.file_format,
        "width": image.width,
        "height": image.height,
        "file_size": image.file_size,
        "uploaded_at": image.uploaded_at,
        "image_url": f"/sql/cases/{image.case_id}/images/{image.id}",
    }


@router.post(
    "/{case_id}/images",
    response_model=ImageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_case_image(
    case_id: int,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_case(db, case_id, user.id)
    saved_image = await store_uploaded_image(file, user.id, case_id)
    image = UploadedImage(
        case_id=case_id,
        original_filename=saved_image.original_filename,
        stored_filename=saved_image.stored_filename,
        storage_path=saved_image.storage_path,
        file_format=saved_image.file_format,
        width=saved_image.width,
        height=saved_image.height,
        file_size=saved_image.file_size,
    )
    db.add(image)
    try:
        db.commit()
        db.refresh(image)
    except SQLAlchemyError as error:
        db.rollback()
        saved_image.absolute_path.unlink(missing_ok=True)
        logger.exception("Could not save uploaded image metadata")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image metadata could not be saved to the local database.",
        ) from error
    return _image_response(image)


@router.get("/{case_id}/images", response_model=list[ImageResponse])
def list_case_images(
    case_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_case(db, case_id, user.id)
    images = db.scalars(
        select(UploadedImage)
        .where(UploadedImage.case_id == case_id)
        .order_by(UploadedImage.uploaded_at.desc(), UploadedImage.id.desc())
    )
    return [_image_response(image) for image in images]


@router.get("/{case_id}/images/{image_id}")
def get_case_image(
    case_id: int,
    image_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_case(db, case_id, user.id)
    image = db.scalar(
        select(UploadedImage).where(
            UploadedImage.id == image_id,
            UploadedImage.case_id == case_id,
        )
    )
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found.")

    path = resolve_data_path(image.storage_path)
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The stored image file is missing.",
        )
    media_type = "image/png" if image.file_format == "png" else "image/jpeg"
    return FileResponse(
        path,
        media_type=media_type,
        filename=image.original_filename,
    )
