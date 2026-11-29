import logging
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import RESULTS_DIR, UPLOADS_DIR
from app.core.dependencies import get_current_user
from app.db.models import Case, User
from app.db.session import get_db
from app.schemas import (
    CaseCreateRequest,
    CaseDeleteResponse,
    CaseResponse,
    CaseUpdateRequest,
)
from app.services.ownership import get_owned_case
from app.services.serialization import serialize_case


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sql/cases", tags=["Local Cases"])

CASE_STATUSES = {
    "pending": "Created",
    "created": "Created",
    "awaiting_upload": "Awaiting Upload",
    "uploaded": "Uploaded",
    "processing": "Processing",
    "completed": "Completed",
    "failed": "Failed",
}


def _normalize_status(value: str | None) -> str:
    key = (value or "created").strip().lower().replace(" ", "_")
    normalized = CASE_STATUSES.get(key)
    if normalized is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported case status: {value}.",
        )
    return normalized


def _remove_case_files(user_id: str, case_id: int) -> None:
    data_root = UPLOADS_DIR.parent.resolve()
    for root in (UPLOADS_DIR, RESULTS_DIR):
        target = (root / user_id / str(case_id)).resolve()
        if not target.is_relative_to(data_root):
            raise RuntimeError("Resolved case storage path escaped the data directory.")
        if target.exists():
            shutil.rmtree(target)


@router.get("", response_model=list[CaseResponse])
def list_cases(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cases = db.scalars(
        select(Case)
        .where(Case.user_id == user.id)
        .order_by(Case.created_at.desc(), Case.id.desc())
    )
    return [serialize_case(db, case) for case in cases]


@router.post(
    "",
    response_model=CaseResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_case(
    payload: CaseCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = Case(
        user_id=user.id,
        case_name=payload.case_name,
        imaging_modality=payload.imaging_modality,
        target_vessel=payload.target_vessel,
        description=payload.description,
        notes=payload.notes,
        status=_normalize_status(payload.status),
    )
    db.add(case)
    try:
        db.commit()
        db.refresh(case)
    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Could not save local case")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The case could not be saved to the local database.",
        ) from error
    return serialize_case(db, case)


@router.get("/{case_id}", response_model=CaseResponse)
def get_case(
    case_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return serialize_case(db, get_owned_case(db, case_id, user.id))


@router.patch("/{case_id}", response_model=CaseResponse)
def update_case(
    case_id: int,
    payload: CaseUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = get_owned_case(db, case_id, user.id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one supported case field must be provided.",
        )

    if "case_name" in changes:
        case.case_name = (changes["case_name"] or "").strip()
        if not case.case_name:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Case name must not be blank.",
            )
    if "imaging_modality" in changes:
        case.imaging_modality = changes["imaging_modality"]
    if "target_vessel" in changes:
        case.target_vessel = changes["target_vessel"]
    if "description" in changes:
        case.description = changes["description"]
    if "notes" in changes:
        case.notes = changes["notes"]
    if "status" in changes:
        case.status = _normalize_status(changes["status"])

    try:
        db.commit()
        db.refresh(case)
    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Could not update local case %s", case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The case update could not be saved.",
        ) from error
    return serialize_case(db, case)


@router.delete(
    "/{case_id}",
    response_model=CaseDeleteResponse,
)
def delete_case(
    case_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = get_owned_case(db, case_id, user.id)
    db.delete(case)
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Could not delete local case %s", case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The case could not be deleted from the local database.",
        ) from error

    try:
        _remove_case_files(user.id, case_id)
    except OSError as error:
        logger.exception("Local case %s was deleted but files remain", case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "The case record was deleted, but associated files could not "
                "be completely removed. Check the backend data directory."
            ),
        ) from error

    return CaseDeleteResponse(message="Case deleted.", case_id=case_id)