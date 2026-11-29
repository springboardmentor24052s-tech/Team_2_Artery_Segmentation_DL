import numpy as np
from scipy.ndimage import median_filter

from app.services.branch_diameter import calculate_branch_diameters
from app.services.centerline import extract_centerline
from app.services.severity_classification import classify_stenosis_severity


def evaluate_pixel_narrowing(
    cleaned_mask: np.ndarray,
    centerline_result: dict | None = None,
) -> dict:
    if centerline_result is None:
        centerline_result = extract_centerline(cleaned_mask)
    diameter_result = calculate_branch_diameters(
        cleaned_mask,
        centerline_result["centerline_mask"],
    )
    results = []

    for branch in diameter_result["branches"]:
        profile = branch["diameter_profile"]
        diameters = np.array(
            [point["diameter_pixels"] for point in profile],
            dtype=float,
        )
        if (
            len(diameters) == 0
            or not np.all(np.isfinite(diameters))
            or np.any(diameters < 0)
        ):
            continue

        reference_window = 10
        if len(diameters) < 2 * reference_window + 5:
            continue

        smoothed = median_filter(diameters, size=5, mode="nearest")
        candidates = []

        for index in range(reference_window, len(smoothed) - reference_window):
            left_reference = float(
                np.median(smoothed[index - reference_window : index])
            )
            right_reference = float(
                np.median(
                    smoothed[index + 1 : index + 1 + reference_window]
                )
            )
            if left_reference <= 0 or right_reference <= 0:
                continue

            reference = (left_reference + right_reference) / 2.0
            minimum = float(smoothed[index])
            if minimum >= left_reference or minimum >= right_reference:
                continue

            asymmetry = abs(left_reference - right_reference) / reference * 100.0
            narrowing = max(0.0, (1.0 - minimum / reference) * 100.0)
            quality = (
                "relatively_consistent"
                if asymmetry <= 15
                else "needs_review"
                if asymmetry <= 30
                else "poor"
            )
            candidates.append(
                {
                    "position": int(index),
                    "x": int(profile[index]["x"]),
                    "y": int(profile[index]["y"]),
                    "minimum_diameter_pixels": round(minimum, 3),
                    "left_reference_pixels": round(left_reference, 3),
                    "right_reference_pixels": round(right_reference, 3),
                    "reference_diameter_pixels": round(reference, 3),
                    "reference_asymmetry_percent": round(asymmetry, 2),
                    "estimated_narrowing_percent": round(narrowing, 2),
                    "reference_quality": quality,
                    "severity_classification": classify_stenosis_severity(
                        narrowing
                    ),
                }
            )

        if candidates:
            results.append(
                {
                    "branch_id": int(branch["branch_id"]),
                    "branch_length": len(profile),
                    "candidate_count": len(candidates),
                    "deepest_candidate": max(
                        candidates,
                        key=lambda candidate: candidate[
                            "estimated_narrowing_percent"
                        ],
                    ),
                }
            )

    report = {
        "geometry_mask_model": "Syntax U-Net",
        "geometry_model_type": "syntax",
        "analysis_type": "experimental_pixel_based_narrowing",
        "measurement_unit": "pixels",
        "measurement_method": "2 x Euclidean distance transform",
        "branches_extracted": diameter_result["branch_count"],
        "branches_evaluated": len(results),
        "experimental": True,
        "clinically_validated": False,
        "severity_classification_enabled": True,
        "severity_thresholds": "provisional",
        "results": results,
        "notice": (
            "Experimental pixel-based narrowing estimates and provisional "
            "severity categories only. The vessel geometry is predicted by "
            "Syntax U-Net. Severity thresholds are not clinically validated. "
            "This output is not a clinical diagnosis or a validated stenosis "
            "measurement."
        ),
    }

    return {
        "centerline": centerline_result,
        "diameters": diameter_result,
        "report": report,
    }
