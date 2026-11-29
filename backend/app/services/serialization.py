from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Analysis, Case


def serialize_analysis(analysis: Analysis) -> dict:
    summary = analysis.result_summary or {}
    return {
        "analysis_id": analysis.id,
        "image_id": analysis.image_id,
        "model_name": analysis.model_name,
        "analysis_status": analysis.analysis_status,
        "started_at": analysis.started_at,
        "completed_at": analysis.completed_at,
        "error_message": analysis.error_message,
        "result": summary.get("presentation"),
    }


def serialize_case(db: Session, case: Case) -> dict:
    latest = db.scalar(
        select(Analysis)
        .where(Analysis.case_id == case.id)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .limit(1)
    )
    return {
        "case_id": case.id,
        "user_id": case.user_id,
        "case_name": case.case_name,
        "imaging_modality": case.imaging_modality,
        "target_vessel": case.target_vessel,
        "status": case.status,
        "description": case.description,
        "notes": case.notes,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "latest_analysis": serialize_analysis(latest) if latest else None,
    }
