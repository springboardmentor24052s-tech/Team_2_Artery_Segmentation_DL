from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Case


def get_owned_case(db: Session, case_id: int, user_id: str) -> Case:
    case = db.scalar(
        select(Case).where(Case.id == case_id, Case.user_id == user_id)
    )
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case not found.",
        )
    return case
