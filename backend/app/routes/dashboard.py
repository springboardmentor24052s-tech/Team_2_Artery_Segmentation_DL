from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import BACKEND_DIR
from app.core.dependencies import get_current_user
from app.db.models import (
    Analysis,
    Case,
    GeometryResult,
    SegmentationResult,
    UploadedImage,
    User,
)
from app.db.session import get_db


router = APIRouter(prefix="/dashboard", tags=["Local Dashboard"])


def _workflow_key(model_name: str) -> str:
    normalized = (model_name or "").lower()
    has_syntax = "syntax" in normalized
    has_attention = "attention" in normalized or "stenosis" in normalized
    if has_syntax and has_attention:
        return "combined"
    if has_syntax:
        return "syntax"
    if has_attention:
        return "stenosis"
    return "other"


@router.get("/summary")
def get_dashboard_summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case_filter = Case.user_id == user.id
    total_cases = db.scalar(
        select(func.count(Case.id)).where(case_filter)
    ) or 0
    total_scans = db.scalar(
        select(func.count(UploadedImage.id))
        .join(Case, UploadedImage.case_id == Case.id)
        .where(case_filter)
    ) or 0

    status_rows = db.execute(
        select(Analysis.analysis_status, func.count(Analysis.id))
        .join(Case, Analysis.case_id == Case.id)
        .where(case_filter)
        .group_by(Analysis.analysis_status)
    ).all()
    statuses = {
        str(status or "").lower(): count
        for status, count in status_rows
    }
    total_analyses = sum(statuses.values())

    workflow_rows = db.execute(
        select(Analysis.model_name, func.count(Analysis.id))
        .join(Case, Analysis.case_id == Case.id)
        .where(case_filter)
        .group_by(Analysis.model_name)
    ).all()
    workflows = {"syntax": 0, "stenosis": 0, "combined": 0, "other": 0}
    for model_name, count in workflow_rows:
        workflows[_workflow_key(model_name)] += count

    analysis_rows = db.execute(
        select(Analysis.case_id, Analysis.result_summary)
        .join(Case, Analysis.case_id == Case.id)
        .where(
            case_filter,
            Analysis.analysis_status == "completed",
        )
    ).all()
    candidate_case_ids = set()
    zero_candidate_case_ids = set()
    candidate_total = 0
    valid_detection_analyses = 0

    for case_id, result_summary in analysis_rows:
        if not isinstance(result_summary, dict):
            continue
        presentation = result_summary.get("presentation")
        if not isinstance(presentation, dict):
            continue
        localization = presentation.get("localization")
        if not isinstance(localization, dict):
            continue
        count = localization.get("candidate_count")
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            continue

        valid_detection_analyses += 1
        candidate_total += count
        if count:
            candidate_case_ids.add(case_id)
        else:
            zero_candidate_case_ids.add(case_id)

    segmented_analyses = db.scalar(
        select(func.count(func.distinct(SegmentationResult.analysis_id)))
        .join(Analysis, SegmentationResult.analysis_id == Analysis.id)
        .join(Case, Analysis.case_id == Case.id)
        .where(
            case_filter,
            Analysis.analysis_status == "completed",
        )
    ) or 0
    geometry_rows = db.execute(
        select(
            GeometryResult.analysis_id,
            GeometryResult.branch_count,
            GeometryResult.diameter_measurements,
            GeometryResult.geometry_metadata,
        )
        .join(Analysis, GeometryResult.analysis_id == Analysis.id)
        .join(Case, Analysis.case_id == Case.id)
        .where(case_filter, Analysis.analysis_status == "completed")
    ).all()
    geometry_analysis_ids = {row.analysis_id for row in geometry_rows}
    branches_extracted = sum(row.branch_count for row in geometry_rows)
    branches_evaluated = sum(
        len(row.diameter_measurements)
        for row in geometry_rows
        if isinstance(row.diameter_measurements, list)
    )
    experimental_geometry_reports = sum(
        bool((row.geometry_metadata or {}).get("experimental"))
        for row in geometry_rows
        if isinstance(row.geometry_metadata, dict)
    )

    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=6)
    activity_rows = db.execute(
        select(
            func.date(Analysis.created_at),
            Analysis.analysis_status,
            func.count(Analysis.id),
        )
        .join(Case, Analysis.case_id == Case.id)
        .where(
            case_filter,
            func.date(Analysis.created_at) >= first_day.isoformat(),
        )
        .group_by(func.date(Analysis.created_at), Analysis.analysis_status)
    ).all()
    activity = {}
    for offset in range(7):
        day = (first_day + timedelta(days=offset)).isoformat()
        activity[day] = {"completed": 0, "processing": 0, "failed": 0}
    for day, analysis_status, count in activity_rows:
        day_key = str(day)
        if day_key in activity:
            status_key = str(analysis_status or "").lower()
            if status_key in activity[day_key]:
                activity[day_key][status_key] = count

    recent_rows = db.execute(
        select(
            Analysis.id,
            Analysis.case_id,
            Case.case_name,
            Analysis.model_name,
            Analysis.analysis_status,
            Analysis.created_at,
        )
        .join(Case, Analysis.case_id == Case.id)
        .where(case_filter)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .limit(5)
    ).all()
    recent_analyses = [
        {
            "analysis_id": analysis_id,
            "case_id": case_id,
            "case_name": case_name,
            "model_name": model_name,
            "analysis_status": analysis_status,
            "created_at": created_at.isoformat() if created_at else None,
        }
        for (
            analysis_id,
            case_id,
            case_name,
            model_name,
            analysis_status,
            created_at,
        ) in recent_rows
    ]

    results_dir = BACKEND_DIR / "results"
    return {
        "total_cases": total_cases,
        "total_scans": total_scans,
        "total_analyses": total_analyses,
        "completed_analyses": statuses.get("completed", 0),
        "processing_analyses": statuses.get("processing", 0),
        "failed_analyses": statuses.get("failed", 0),
        "segmented_analyses": segmented_analyses,
        "geometry_analyses": len(geometry_analysis_ids),
        "branches_extracted": branches_extracted,
        "branches_evaluated": branches_evaluated,
        "experimental_geometry_reports": experimental_geometry_reports,
        "workflow_distribution": workflows,
        "candidate_summary": {
            "candidate_total": candidate_total,
            "valid_detection_analyses": valid_detection_analyses,
            "cases_with_candidates": len(candidate_case_ids),
            "cases_without_candidates": len(
                zero_candidate_case_ids - candidate_case_ids
            ),
        },
        "activity_by_day": [
            {"date": day, **activity[day]}
            for day in sorted(activity)
        ],
        "recent_analyses": recent_analyses,
        "available_models": {
            "syntax_unet": (results_dir / "unet_syntax_improved.pth").is_file(),
            "attention_unet_v4": (
                results_dir / "attention_unet_stenosis_v4.pth"
            ).is_file(),
        },
    }
