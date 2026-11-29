import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, Response
from reportlab.platypus.doctemplate import LayoutError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.core.config import RESULTS_DIR
from app.core.dependencies import get_current_user
from app.db.models import (
    Analysis,
    Case,
    GeometryResult,
    SegmentationResult,
    StenosisResult,
    UploadedImage,
    User,
)
from app.db.session import get_db
from app.services.explainability import generate_gradcam
from app.services.file_storage import (
    resolve_data_path,
    result_directory,
    store_uploaded_image,
)
from app.services.ownership import get_owned_case
from app.services.pdf_reports import build_analysis_pdf
from app.services.persistent_analysis import run_persistent_analysis
from app.services.serialization import serialize_analysis, serialize_case


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sql/cases", tags=["Local Analysis"])


def _get_case_image(
    db: Session,
    case_id: int,
    image_id: int,
) -> UploadedImage:
    image = db.scalar(
        select(UploadedImage).where(
            UploadedImage.id == image_id,
            UploadedImage.case_id == case_id,
        )
    )
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found.")
    return image


def _get_owned_analysis(
    db: Session,
    case_id: int,
    analysis_id: int,
    user_id: str,
) -> Analysis:
    get_owned_case(db, case_id, user_id)
    analysis = db.scalar(
        select(Analysis)
        .join(Case, Analysis.case_id == Case.id)
        .where(
            Analysis.id == analysis_id,
            Analysis.case_id == case_id,
            Case.user_id == user_id,
        )
        .options(joinedload(Analysis.image))
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return analysis


@router.post("/{case_id}/analyses")
def run_case_analysis(
    case_id: int,
    image_id: int,
    model_type: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = get_owned_case(db, case_id, user.id)
    image = _get_case_image(db, case_id, image_id)
    source_path = resolve_data_path(image.storage_path)
    if not source_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The uploaded image file is missing from local storage.",
        )
    if model_type not in {"syntax", "stenosis", "combined"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Model type must be syntax, stenosis, or combined.",
        )

    analysis = Analysis(
        case_id=case.id,
        image_id=image.id,
        model_name={
            "syntax": "Syntax U-Net",
            "stenosis": "Attention U-Net V4",
            "combined": "Syntax U-Net + Attention U-Net V4",
        }[model_type],
        analysis_status="processing",
    )
    case.status = "Processing"
    db.add(analysis)
    try:
        db.commit()
        db.refresh(analysis)
    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Could not create analysis record")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The analysis could not be recorded in the local database.",
        ) from error

    try:
        output = run_persistent_analysis(
            source_path=source_path,
            image_storage_path=image.storage_path,
            user_id=user.id,
            case_id=case.id,
            image_id=image.id,
            analysis_id=analysis.id,
            model_type=model_type,
        )
        presentation = output["presentation"]
        presentation["file"].update(
            {
                "name": image.original_filename,
                "size": image.file_size,
                "uploadedAt": image.uploaded_at.isoformat(),
            }
        )

        for result in output["segmentation_rows"]:
            db.add(
                SegmentationResult(
                    analysis_id=analysis.id,
                    **result,
                )
            )
        if output["geometry_record"] is not None:
            db.add(
                GeometryResult(
                    analysis_id=analysis.id,
                    **output["geometry_record"],
                )
            )
        for result in output["stenosis_records"]:
            db.add(StenosisResult(analysis_id=analysis.id, **result))

        analysis.analysis_status = "completed"
        analysis.completed_at = datetime.now(timezone.utc)
        analysis.result_summary = {
            "presentation": presentation,
            "artifacts": output["artifacts"],
        }
        case.status = "Completed"
        db.commit()
        return {
            "analysis_id": analysis.id,
            "image_id": image.id,
            "analysis_status": analysis.analysis_status,
            **presentation,
        }
    except FileNotFoundError as error:
        message = "A required model checkpoint is missing. Check backend/results."
        _mark_analysis_failed(db, analysis.id, case.id, message)
        logger.exception("Local model checkpoint is unavailable")
        _remove_partial_results(user.id, case.id, analysis.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=message,
        ) from error
    except Exception as error:
        message = f"Analysis failed: {str(error)[:500]}"
        try:
            db.rollback()
            _mark_analysis_failed(db, analysis.id, case.id, message)
        except SQLAlchemyError:
            logger.exception("Could not persist failed analysis state")
        _remove_partial_results(user.id, case.id, analysis.id)
        logger.exception("Persistent local analysis failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The analysis failed and was not reported as successful.",
        ) from error


def _mark_analysis_failed(
    db: Session,
    analysis_id: int,
    case_id: int,
    message: str,
) -> None:
    analysis = db.get(Analysis, analysis_id)
    case = db.get(Case, case_id)
    if analysis is None or case is None:
        raise SQLAlchemyError("Analysis or case record disappeared during inference.")
    analysis.analysis_status = "failed"
    analysis.error_message = message
    analysis.completed_at = datetime.now(timezone.utc)
    case.status = "Failed"
    db.commit()


def _remove_partial_results(user_id: str, case_id: int, analysis_id: int) -> None:
    data_root = RESULTS_DIR.parent.resolve()
    directory = (RESULTS_DIR / user_id / str(case_id) / str(analysis_id)).resolve()
    if not directory.is_relative_to(data_root):
        raise RuntimeError("Analysis result directory escaped the local data root.")
    if directory.exists():
        shutil.rmtree(directory)


@router.get("/{case_id}/analyses")
def list_case_analyses(
    case_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_case(db, case_id, user.id)
    analyses = db.scalars(
        select(Analysis)
        .where(Analysis.case_id == case_id)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
    )
    return [serialize_analysis(analysis) for analysis in analyses]


@router.get("/{case_id}/analyses/{analysis_id}")
def get_case_analysis(
    case_id: int,
    analysis_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return serialize_analysis(
        _get_owned_analysis(db, case_id, analysis_id, user.id)
    )


@router.get("/{case_id}/analyses/{analysis_id}/report.pdf")
def download_analysis_report(
    case_id: int,
    analysis_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = _get_owned_analysis(db, case_id, analysis_id, user.id)
    case = get_owned_case(db, case_id, user.id)
    try:
        pdf_content = build_analysis_pdf(case, analysis)
    except (OSError, ValueError, LayoutError) as error:
        logger.exception(
            "PDF report generation failed for case %s analysis %s",
            case_id,
            analysis_id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The report could not be generated from the saved analysis.",
        ) from error
    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="arteryai_case_{case_id}_'
                f'analysis_{analysis_id}_report.pdf"'
            )
        },
    )


@router.post(
    "/{case_id}/analyses/{analysis_id}/explainability/gradcam"
)
async def generate_case_gradcam(
    case_id: int,
    analysis_id: int,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = _get_owned_analysis(db, case_id, analysis_id, user.id)
    if analysis.analysis_status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Grad-CAM requires a completed saved analysis.",
        )

    temporary_image = None
    generated_paths = []
    try:
        temporary_image = await store_uploaded_image(file, user.id, case_id)
        output_dir = result_directory(user.id, case_id, analysis_id)
        result = generate_gradcam(
            image_path=temporary_image.absolute_path,
            output_dir=output_dir,
        )
        generated_paths = [
            Path(result["heatmap_path"]).resolve(),
            Path(result["overlay_path"]).resolve(),
        ]
        if any(not path.is_relative_to(output_dir.resolve()) for path in generated_paths):
            raise RuntimeError("Grad-CAM output escaped the analysis directory.")

        data_root = RESULTS_DIR.parent.resolve()
        summary = dict(analysis.result_summary or {})
        artifacts = dict(summary.get("artifacts") or {})
        artifacts["gradcam-heatmap"] = generated_paths[0].relative_to(
            data_root
        ).as_posix()
        artifacts["gradcam-overlay"] = generated_paths[1].relative_to(
            data_root
        ).as_posix()
        presentation = dict(summary.get("presentation") or {})
        presentation["gradcam"] = {
            "method": result["method"],
            "target_layer": result["target_layer"],
            "experimental": result["experimental"],
            "heatmap_url": (
                f"/api/v1/sql/cases/{case_id}/analyses/{analysis_id}"
                "/artifacts/gradcam-heatmap"
            ),
            "overlay_url": (
                f"/api/v1/sql/cases/{case_id}/analyses/{analysis_id}"
                "/artifacts/gradcam-overlay"
            ),
        }
        summary["artifacts"] = artifacts
        summary["presentation"] = presentation
        analysis.result_summary = summary
        db.commit()
        return {"success": True, **presentation["gradcam"]}
    except FileNotFoundError as error:
        db.rollback()
        for path in generated_paths:
            path.unlink(missing_ok=True)
        logger.exception("Grad-CAM checkpoint is unavailable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The Attention U-Net V4 checkpoint is unavailable.",
        ) from error
    except HTTPException:
        db.rollback()
        for path in generated_paths:
            path.unlink(missing_ok=True)
        raise
    except Exception as error:
        db.rollback()
        for path in generated_paths:
            path.unlink(missing_ok=True)
        logger.exception("Local Grad-CAM generation failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Grad-CAM failed and was not reported as successful.",
        ) from error
    finally:
        if temporary_image is not None:
            temporary_image.absolute_path.unlink(missing_ok=True)
        await file.close()


@router.post("/{case_id}/analyses/{analysis_id}/geometry/{operation}")
def get_persisted_geometry_result(
    case_id: int,
    analysis_id: int,
    operation: str,
    model_type: str = "syntax",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = _get_owned_analysis(db, case_id, analysis_id, user.id)
    if model_type not in {"syntax", "stenosis"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Model type must be syntax or stenosis.",
        )

    presentation = (analysis.result_summary or {}).get("presentation", {})
    geometry = presentation.get("geometryResults") or {}
    operation_fields = {
        "postprocessing": "postprocessing",
        "centerline": "centerline",
        "stenosis-report": "stenosisReport",
    }
    field = operation_fields.get(operation)
    if field is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The requested geometry operation is not available.",
        )

    result = geometry.get(model_type, {}).get(field)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"No persisted {operation} result is available for the "
                f"{model_type} model in this analysis."
            ),
        )
    return result


@router.get("/{case_id}/analyses/{analysis_id}/artifacts/{artifact_name}")
def get_analysis_artifact(
    case_id: int,
    analysis_id: int,
    artifact_name: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = _get_owned_analysis(db, case_id, analysis_id, user.id)
    artifacts = (analysis.result_summary or {}).get("artifacts", {})
    relative_path = artifacts.get(artifact_name)
    if not relative_path:
        raise HTTPException(status_code=404, detail="Analysis artifact not found.")

    artifact_path = resolve_data_path(relative_path)
    if not artifact_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The analysis artifact is missing from local storage.",
        )
    media_type = {
        ".png": "image/png",
        ".json": "application/json",
    }.get(artifact_path.suffix.lower(), "application/octet-stream")
    return FileResponse(artifact_path, media_type=media_type)


@router.get("/{case_id}/summary")
def get_case_summary(
    case_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = get_owned_case(db, case_id, user.id)
    return serialize_case(db, case)
