import json
from pathlib import Path

import cv2
import numpy as np

from app.services.candidate_extraction import extract_stenosis_candidates
from app.services.centerline import extract_centerline
from app.services.file_storage import result_directory
from app.services.localization import localize_stenosis_candidates
from app.services.postprocessing import postprocess_mask
from app.services.segmentation import predict_segmentation, predict_stenosis
from app.services.stenosis_measurement import evaluate_pixel_narrowing
from app.services.branch_diameter import calculate_branch_diameters


def _write_image(path: Path, image: np.ndarray) -> None:
    if not cv2.imwrite(str(path), image) or not path.is_file():
        raise OSError(f"Could not save result artifact {path.name}.")


def _write_overlay(
    original_image: np.ndarray,
    mask: np.ndarray,
    color: tuple[int, int, int],
    path: Path,
) -> None:
    base = cv2.cvtColor(original_image, cv2.COLOR_GRAY2BGR)
    overlay = np.zeros_like(base)
    overlay[mask > 0] = color
    _write_image(path, cv2.addWeighted(base, 0.72, overlay, 0.28, 0))


def _write_mask_overlay(
    base_mask: np.ndarray,
    overlay_mask: np.ndarray,
    color: tuple[int, int, int],
    path: Path,
) -> None:
    base = cv2.cvtColor(base_mask, cv2.COLOR_GRAY2BGR)
    overlay = np.zeros_like(base)
    overlay[overlay_mask > 0] = color
    _write_image(path, cv2.addWeighted(base, 0.78, overlay, 0.55, 0))


def _artifact_url(case_id: int, analysis_id: int, name: str) -> str:
    return (
        f"/api/v1/sql/cases/{case_id}/analyses/{analysis_id}"
        f"/artifacts/{name}"
    )


def _relative_result_path(path: Path) -> str:
    from app.core.config import DATA_DIR

    return path.resolve().relative_to(DATA_DIR.resolve()).as_posix()


def _make_segmentation_data(
    model_type: str,
    image_id: int,
    image_width: int,
    image_height: int,
    preprocessing: dict,
    syntax_data: dict | None,
    stenosis_data: dict | None,
    geometry_results: dict,
    candidate_extraction: dict | None,
    localization: dict | None,
    original_url: str,
) -> dict:
    models = [
        item["model"]
        for item in (syntax_data, stenosis_data)
        if item is not None
    ]
    primary_data = (
        stenosis_data
        if model_type == "stenosis" and stenosis_data is not None
        else syntax_data or stenosis_data
    )
    syntax_geometry = geometry_results.get("syntax") or {}
    geometry_analysis = None
    if syntax_geometry:
        geometry_analysis = {
            **syntax_geometry["stenosisReport"],
            "success": True,
            "image_id": image_id,
        }

    return {
        "imageId": image_id,
        "model": (
            " + ".join(models)
            if model_type == "combined"
            else primary_data["model"]
        ),
        "modelType": model_type,
        "foregroundPixels": primary_data["foreground_pixels"],
        "maskUrl": primary_data["mask_url"],
        "overlayUrl": primary_data["overlay_url"],
        "probabilityMapUrl": (
            stenosis_data["probability_map_url"]
            if stenosis_data
            else syntax_data.get("probability_map_url")
        ),
        "originalImageUrl": original_url,
        "preprocessing": preprocessing,
        "stenosisMaskUrl": stenosis_data["mask_url"] if stenosis_data else None,
        "localizedImageUrl": (
            localization["localized_image_url"] if localization else None
        ),
        "syntaxSegmentation": syntax_data,
        "stenosisSegmentation": stenosis_data,
        "candidateExtraction": candidate_extraction,
        "localization": localization,
        "geometryAnalysis": geometry_analysis,
        "geometryResults": geometry_results,
        "imageDimensions": {"width": image_width, "height": image_height},
        "notice": (
            "Research output only. Pixel-based narrowing and severity are "
            "experimental and not clinically validated."
        ),
    }


def run_persistent_analysis(
    *,
    source_path: Path,
    image_storage_path: str,
    user_id: str,
    case_id: int,
    image_id: int,
    analysis_id: int,
    model_type: str,
) -> dict:
    if model_type not in {"syntax", "stenosis", "combined"}:
        raise ValueError("Model type must be syntax, stenosis, or combined.")

    result_dir = result_directory(user_id, case_id, analysis_id)
    artifacts: dict[str, str] = {}
    segmentation_rows = []
    syntax_data = None
    stenosis_data = None
    geometry_results = {}
    geometry_record = None
    stenosis_records = []
    candidate_extraction = None
    localization = None
    centerline_data = None
    postprocessing_data = None
    report = None
    width = height = 0

    original = cv2.imread(str(source_path), cv2.IMREAD_GRAYSCALE)
    if original is None:
        raise ValueError("The stored input image could not be decoded by OpenCV.")
    height, width = original.shape
    original_url = f"/api/v1/sql/cases/{case_id}/images/{image_id}"
    artifacts["original"] = image_storage_path

    syntax_prediction = None
    stenosis_prediction = None
    syntax_support_error = None
    if model_type in {"syntax", "combined"}:
        syntax_prediction = predict_segmentation(source_path)
    elif model_type == "stenosis":
        try:
            syntax_prediction = predict_segmentation(source_path)
        except FileNotFoundError:
            syntax_support_error = (
                "The Syntax U-Net checkpoint is unavailable; vessel "
                "centerline and diameter outputs were not generated."
            )
    if model_type in {"stenosis", "combined"}:
        stenosis_prediction = predict_stenosis(source_path)

    preprocessing_prediction = syntax_prediction or stenosis_prediction
    preprocessing_output = preprocessing_prediction["preprocessing"]
    grayscale_path = result_dir / "preprocessing_grayscale.png"
    normalized_path = result_dir / "preprocessing_normalized.png"
    _write_image(
        grayscale_path,
        preprocessing_output["grayscale_image"],
    )
    _write_image(
        normalized_path,
        np.clip(
            np.round(preprocessing_output["normalized_image"] * 255.0),
            0,
            255,
        ).astype(np.uint8),
    )
    artifacts["preprocessing-grayscale"] = _relative_result_path(grayscale_path)
    artifacts["preprocessing-normalized"] = _relative_result_path(normalized_path)
    preprocessing = {
        "source_image_url": original_url,
        "normalization": preprocessing_output["normalization"],
        "normalized_range": [0.0, 1.0],
        "model_input_shape": preprocessing_output["model_input_shape"],
        "stages": [
            {
                "name": "original",
                "label": "Original uploaded image",
                "image_url": original_url,
                "description": "Original stored upload; no preprocessing applied.",
            },
            {
                "name": "grayscale",
                "label": "Grayscale",
                "image_url": _artifact_url(
                    case_id, analysis_id, "preprocessing-grayscale"
                ),
                "description": "Decoded as a single-channel grayscale image.",
            },
            {
                "name": "normalized",
                "label": "Normalized image",
                "image_url": _artifact_url(
                    case_id, analysis_id, "preprocessing-normalized"
                ),
                "description": (
                    "The grayscale uint8 values divided by 255 to produce "
                    "float32 values in [0, 1], displayed rescaled to 8-bit."
                ),
            },
            {
                "name": "model_input",
                "label": "Final model input",
                "image_url": _artifact_url(
                    case_id, analysis_id, "preprocessing-normalized"
                ),
                "description": (
                    "The normalized grayscale plane with batch and channel "
                    "dimensions added for the model tensor."
                ),
            },
        ],
        "not_applied": ["Contrast enhancement", "Denoising"],
    }

    if syntax_prediction is not None:
        mask_path = result_dir / "syntax_mask.png"
        probability_path = result_dir / "syntax_probability.png"
        overlay_path = result_dir / "syntax_overlay.png"
        _write_image(mask_path, syntax_prediction["mask"])
        _write_image(
            probability_path,
            np.round(syntax_prediction["probability_map"] * 255).astype(np.uint8),
        )
        _write_overlay(original, syntax_prediction["mask"], (0, 220, 60), overlay_path)
        syntax_data = {
            "model": "Syntax U-Net",
            "foreground_pixels": int(np.count_nonzero(syntax_prediction["mask"])),
            "mask_url": _artifact_url(case_id, analysis_id, "syntax-mask"),
            "overlay_url": _artifact_url(case_id, analysis_id, "syntax-overlay"),
            "probability_map_url": _artifact_url(
                case_id, analysis_id, "syntax-probability"
            ),
        }
        artifacts.update(
            {
                "syntax-mask": _relative_result_path(mask_path),
                "syntax-overlay": _relative_result_path(overlay_path),
                "syntax-probability": _relative_result_path(probability_path),
            }
        )
        segmentation_rows.append(
            {
                "model_name": "Syntax U-Net",
                "mask_path": artifacts["syntax-mask"],
                "probability_map_path": artifacts["syntax-probability"],
                "original_image_path": image_storage_path,
                "foreground_pixel_count": syntax_data["foreground_pixels"],
                "image_width": width,
                "image_height": height,
                "result_metadata": {
                    "overlay_path": artifacts["syntax-overlay"],
                    "threshold": 0.5,
                },
            }
        )

    if stenosis_prediction is not None:
        mask_path = result_dir / "stenosis_mask.png"
        probability_path = result_dir / "stenosis_probability.png"
        overlay_path = result_dir / "stenosis_overlay.png"
        _write_image(mask_path, stenosis_prediction["mask"])
        _write_image(
            probability_path,
            np.round(stenosis_prediction["probability_map"] * 255).astype(
                np.uint8
            ),
        )
        _write_overlay(
            original, stenosis_prediction["mask"], (0, 60, 255), overlay_path
        )
        stenosis_data = {
            "model": "Attention U-Net V4",
            "foreground_pixels": int(
                np.count_nonzero(stenosis_prediction["mask"])
            ),
            "mask_url": _artifact_url(case_id, analysis_id, "stenosis-mask"),
            "overlay_url": _artifact_url(
                case_id, analysis_id, "stenosis-overlay"
            ),
            "probability_map_url": _artifact_url(
                case_id, analysis_id, "stenosis-probability"
            ),
        }
        artifacts.update(
            {
                "stenosis-mask": _relative_result_path(mask_path),
                "stenosis-overlay": _relative_result_path(overlay_path),
                "stenosis-probability": _relative_result_path(probability_path),
            }
        )
        segmentation_rows.append(
            {
                "model_name": "Attention U-Net V4",
                "mask_path": artifacts["stenosis-mask"],
                "probability_map_path": artifacts["stenosis-probability"],
                "original_image_path": image_storage_path,
                "foreground_pixel_count": stenosis_data["foreground_pixels"],
                "image_width": width,
                "image_height": height,
                "result_metadata": {
                    "overlay_path": artifacts["stenosis-overlay"],
                    "threshold": 0.2,
                },
            }
        )

    if syntax_prediction is not None:
        postprocessed = postprocess_mask(syntax_prediction["mask"])
        cleaned_path = result_dir / "syntax_cleaned_mask.png"
        _write_image(cleaned_path, postprocessed["mask"])
        artifacts["cleaned-mask"] = _relative_result_path(cleaned_path)

        centerline = extract_centerline(postprocessed["mask"])
        centerline_path = result_dir / "syntax_centerline.png"
        centerline_overlay_path = result_dir / "syntax_centerline_overlay.png"
        centerline_mask_overlay_path = (
            result_dir / "syntax_centerline_on_cleaned_mask.png"
        )
        _write_image(centerline_path, centerline["centerline_mask"])
        _write_overlay(
            original,
            centerline["centerline_mask"],
            (0, 255, 255),
            centerline_overlay_path,
        )
        _write_mask_overlay(
            postprocessed["mask"],
            centerline["centerline_mask"],
            (0, 0, 255),
            centerline_mask_overlay_path,
        )
        artifacts["centerline"] = _relative_result_path(centerline_path)
        artifacts["centerline-overlay"] = _relative_result_path(
            centerline_overlay_path
        )
        artifacts["centerline-mask-overlay"] = _relative_result_path(
            centerline_mask_overlay_path
        )

        geometry = evaluate_pixel_narrowing(
            postprocessed["mask"],
            centerline_result=centerline,
        )
        report = {
            **geometry["report"],
            "image_id": image_id,
            "status": "success",
            "report_url": _artifact_url(case_id, analysis_id, "stenosis-report"),
        }
        report_path = result_dir / "stenosis_report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        artifacts["stenosis-report"] = _relative_result_path(report_path)

        centerline_data = {
            "status": "success",
            "image_id": image_id,
            "source_model": "Syntax U-Net",
            "centerline_url": _artifact_url(case_id, analysis_id, "centerline"),
            "centerline_overlay_url": _artifact_url(
                case_id, analysis_id, "centerline-overlay"
            ),
            "centerline_mask_overlay_url": _artifact_url(
                case_id, analysis_id, "centerline-mask-overlay"
            ),
            "statistics": {
                "centerline_pixel_count": centerline["centerline_pixel_count"],
                "endpoint_count": centerline["endpoint_count"],
                "junction_count": centerline["junction_count"],
                "diameter_statistics": centerline["diameter_statistics"],
                "diameter_values_pixels": centerline["diameter_values_pixels"],
            },
        }
        postprocessing_data = {
            "status": "success",
            "image_id": image_id,
            "cleaned_mask_url": _artifact_url(
                case_id, analysis_id, "cleaned-mask"
            ),
            "statistics": {
                "original_foreground_pixels": postprocessed[
                    "original_foreground_pixels"
                ],
                "cleaned_foreground_pixels": postprocessed[
                    "cleaned_foreground_pixels"
                ],
                "removed_pixels": postprocessed["removed_pixels"],
                "component_count": postprocessed["component_count"],
                "components": postprocessed["components"],
            },
        }
        geometry_results = {
            "syntax": {
                "postprocessing": postprocessing_data,
                "centerline": centerline_data,
                "stenosisReport": report,
            }
        }
        geometry_record = {
            "centerline_path": artifacts["centerline"],
            "branch_count": geometry["diameters"]["branch_count"],
            "centerline_pixel_count": centerline["centerline_pixel_count"],
            "diameter_measurements": geometry["diameters"]["branches"],
            "geometry_metadata": {
                "postprocessing": postprocessing_data["statistics"],
                "geometry_source_model": "Syntax U-Net",
                "measurement_method": geometry["diameters"][
                    "measurement_method"
                ],
                "experimental": True,
                "clinically_validated": False,
            },
            "measurement_unit": "pixels",
        }
        for branch in report["results"]:
            deepest = branch["deepest_candidate"]
            classification = deepest["severity_classification"]
            stenosis_records.append(
                {
                    "branch_identifier": str(branch["branch_id"]),
                    "stenosis_percentage": deepest[
                        "estimated_narrowing_percent"
                    ],
                    "severity_classification": classification["severity"],
                    "classification_threshold_metadata": classification,
                    "is_clinically_validated": False,
                    "measurement_unit": "percent",
                }
            )

    if stenosis_prediction is not None:
        stenosis_postprocessed = postprocess_mask(stenosis_prediction["mask"])
        stenosis_cleaned_path = result_dir / "stenosis_cleaned_mask.png"
        _write_image(stenosis_cleaned_path, stenosis_postprocessed["mask"])
        artifacts["stenosis-cleaned-mask"] = _relative_result_path(
            stenosis_cleaned_path
        )
        stenosis_postprocessing_data = {
            "status": "success",
            "image_id": image_id,
            "cleaned_mask_url": _artifact_url(
                case_id, analysis_id, "stenosis-cleaned-mask"
            ),
            "statistics": {
                "original_foreground_pixels": stenosis_postprocessed[
                    "original_foreground_pixels"
                ],
                "cleaned_foreground_pixels": stenosis_postprocessed[
                    "cleaned_foreground_pixels"
                ],
                "removed_pixels": stenosis_postprocessed["removed_pixels"],
                "component_count": stenosis_postprocessed["component_count"],
                "components": stenosis_postprocessed["components"],
            },
        }
        geometry_results["stenosis"] = {
            "postprocessing": stenosis_postprocessing_data,
            "centerline": (
                {
                    **centerline_data,
                    "source_model": "Syntax U-Net",
                    "source_mask_url": _artifact_url(
                        case_id, analysis_id, "cleaned-mask"
                    ),
                }
                if centerline_data is not None
                else None
            ),
            "stenosisReport": (
                {
                    **report,
                    "geometry_source_model": "Syntax U-Net",
                }
                if report is not None
                else None
            ),
            "geometry_source_model": (
                "Syntax U-Net" if syntax_prediction is not None else None
            ),
            "geometry_unavailable_reason": syntax_support_error,
        }
        candidate_extraction = extract_stenosis_candidates(
            probability_map=stenosis_prediction["probability_map"],
            binary_mask=stenosis_prediction["mask"],
            min_area=10,
        )
        localization_path = result_dir / "stenosis_localized.png"
        localization_result = localize_stenosis_candidates(
            original_image_path=source_path,
            candidates=candidate_extraction["candidates"],
            output_path=localization_path,
        )
        artifacts["localized-image"] = _relative_result_path(localization_path)
        localization = {
            "candidate_count": candidate_extraction["candidate_count"],
            "localized_candidate_count": localization_result[
                "localized_candidate_count"
            ],
            "results": localization_result["localized_candidates"],
            "localized_image_url": _artifact_url(
                case_id, analysis_id, "localized-image"
            ),
            "notice": (
                "Experimental candidate localization only; candidates are "
                "not confirmed stenosis findings."
            ),
        }

    if not segmentation_rows:
        raise RuntimeError("The selected model produced no segmentation results.")

    segmentation = _make_segmentation_data(
        model_type=model_type,
        image_id=image_id,
        image_width=width,
        image_height=height,
        preprocessing=preprocessing,
        syntax_data=syntax_data,
        stenosis_data=stenosis_data,
        geometry_results=geometry_results,
        candidate_extraction=candidate_extraction,
        localization=localization,
        original_url=original_url,
    )
    file_data = {
        "name": source_path.name,
        "size": source_path.stat().st_size,
        "type": "image/png" if source_path.suffix.lower() == ".png" else "image/jpeg",
        "uploadedAt": None,
        "dimensions": f"{width} x {height} px",
    }
    result = {
        "success": True,
        "caseId": str(case_id),
        "analysisId": analysis_id,
        "imageId": image_id,
        "caseStatus": "Completed",
        "caseSegmentation": segmentation,
        "preprocessing": preprocessing,
        "geometryResults": geometry_results,
        "file": file_data,
        "segmentation": segmentation,
        "modelType": model_type,
        "geometryAnalysis": segmentation["geometryAnalysis"],
        "persistenceWarning": None,
        "maskUrl": segmentation["maskUrl"],
        "overlayUrl": segmentation["overlayUrl"],
        "stenosisMaskUrl": segmentation["stenosisMaskUrl"],
        "probabilityMapUrl": segmentation["probabilityMapUrl"],
        "localizedImageUrl": segmentation["localizedImageUrl"],
        "originalImageUrl": original_url,
        "notice": segmentation["notice"],
    }
    return {
        "presentation": result,
        "segmentation_rows": segmentation_rows,
        "geometry_record": geometry_record,
        "stenosis_records": stenosis_records,
        "artifacts": artifacts,
    }
