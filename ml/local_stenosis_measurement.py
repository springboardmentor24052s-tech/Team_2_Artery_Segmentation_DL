
import cv2
import numpy as np
import pandas as pd

from pathlib import Path
from scipy.ndimage import distance_transform_edt


# ============================================================
# 1. PROJECT PATHS
# ============================================================

ROOT = Path(
    "/content/drive/MyDrive/artery_project/Artery_Project"
)

MAPPING_FILE = ROOT / "outputs/stenosis_analysis/exact_image_mapping.csv"

VESSEL_DIR = ROOT / "data/processed/syntax_structures/test/labels"

CENTERLINE_DIR = ROOT / "data/processed/syntax_centerlines/test/masks"

YOLO_DIR = ROOT / "outputs/stenosis_yolo/localization/labels"

OUTPUT_DIR = ROOT / "outputs/stenosis_analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_CSV = OUTPUT_DIR / "local_stenosis_measurements.csv"


# ============================================================
# 2. CONFIGURATION
# ============================================================

MIN_CANDIDATE_PIXELS = 3
MIN_REFERENCE_PIXELS = 5

REFERENCE_MIN_DISTANCE = 5
REFERENCE_MAX_DISTANCE = 50


# ============================================================
# 3. LOAD MASK
# ============================================================

def read_mask(path):

    image = cv2.imread(
        str(path),
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:
        return None

    return image > 0


# ============================================================
# 4. BRANCH POINT DETECTION
# ============================================================

def get_branchpoint_mask(centerline):

    skeleton = (
        centerline > 0
    ).astype(np.uint8)

    kernel = np.ones(
        (3, 3),
        dtype=np.uint8
    )

    neighbor_count = cv2.filter2D(
        skeleton,
        cv2.CV_16U,
        kernel,
        borderType=cv2.BORDER_CONSTANT
    )

    neighbor_count = (
        neighbor_count -
        skeleton.astype(np.uint16)
    )

    branchpoints = (
        (skeleton == 1) &
        (neighbor_count >= 3)
    )

    return branchpoints


def has_branch_junction(branchpoint_mask, bbox):

    x1, y1, x2, y2 = bbox

    height, width = branchpoint_mask.shape

    x1 = max(0, min(width, x1))
    x2 = max(0, min(width, x2))

    y1 = max(0, min(height, y1))
    y2 = max(0, min(height, y2))

    if x2 <= x1 or y2 <= y1:
        return False

    roi = branchpoint_mask[y1:y2, x1:x2]

    return bool(np.any(roi))


# ============================================================
# 5. SEVERITY CLASSIFICATION
# ============================================================

def classify_severity(narrowing):

    # Experimental categories only.
    # These are not clinically validated grading criteria.

    if narrowing < 25:
        return "Minimal"

    elif narrowing < 50:
        return "Mild"

    elif narrowing < 70:
        return "Moderate"

    else:
        return "Severe"


# ============================================================
# 6. NOT MEASURABLE RESULT
# ============================================================

def not_measurable(
    status,
    stenosis_diameter=np.nan
):

    return {

        "stenosis_diameter_px":
            stenosis_diameter,

        "reference_diameter_px":
            np.nan,

        "narrowing_percentage":
            np.nan,

        "severity":
            "Not measurable",

        "measurement_status":
            status
    }


# ============================================================
# 7. LOCAL DIAMETER MEASUREMENT
# ============================================================

def measure_candidate(
    vessel,
    centerline,
    distance_map,
    bbox
):

    x1, y1, x2, y2 = bbox

    height, width = vessel.shape

    x1 = max(0, min(width, x1))
    x2 = max(0, min(width, x2))

    y1 = max(0, min(height, y1))
    y2 = max(0, min(height, y2))

    if x2 <= x1 or y2 <= y1:

        return not_measurable(
            "Invalid bounding box"
        )

    # Extract centerline coordinates

    ys, xs = np.where(centerline)

    if len(xs) == 0:

        return not_measurable(
            "Empty centerline"
        )

    # Centerline pixels inside candidate box

    inside_box = (
        (xs >= x1) &
        (xs < x2) &
        (ys >= y1) &
        (ys < y2)
    )

    candidate_x = xs[inside_box]
    candidate_y = ys[inside_box]

    if len(candidate_x) < MIN_CANDIDATE_PIXELS:

        return not_measurable(
            "Insufficient candidate centerline"
        )

    # Candidate diameter

    candidate_diameters = (
        2.0 *
        distance_map[candidate_y, candidate_x]
    )

    stenosis_diameter = float(
        np.median(candidate_diameters)
    )

    # --------------------------------------------------------
    # PRELIMINARY REFERENCE DIAMETER
    # --------------------------------------------------------

    dx = np.maximum(
        np.maximum(x1 - xs, 0),
        xs - x2
    )

    dy = np.maximum(
        np.maximum(y1 - ys, 0),
        ys - y2
    )

    box_distance = np.sqrt(
        dx ** 2 + dy ** 2
    )

    reference_selection = (
        (box_distance >= REFERENCE_MIN_DISTANCE) &
        (box_distance <= REFERENCE_MAX_DISTANCE)
    )

    ref_x = xs[reference_selection]
    ref_y = ys[reference_selection]

    if len(ref_x) < MIN_REFERENCE_PIXELS:

        return not_measurable(
            "Insufficient reference centerline",
            round(stenosis_diameter, 3)
        )

    reference_diameters = (
        2.0 *
        distance_map[ref_y, ref_x]
    )

    reference_diameter = float(
        np.median(reference_diameters)
    )

    if (
        not np.isfinite(reference_diameter)
        or reference_diameter <= 0
    ):

        return not_measurable(
            "Invalid reference diameter",
            round(stenosis_diameter, 3)
        )

    # --------------------------------------------------------
    # PERCENTAGE NARROWING
    # --------------------------------------------------------

    narrowing = (
        (reference_diameter - stenosis_diameter)
        / reference_diameter
    ) * 100.0

    # Preserve negative values. Do not clip to zero.

    if narrowing < 0:

        severity = "No narrowing estimate"

        status = (
            "Candidate diameter exceeds reference"
        )

    else:

        severity = classify_severity(narrowing)

        status = (
            "Experimental estimate - requires validation"
        )

    return {

        "stenosis_diameter_px":
            round(stenosis_diameter, 3),

        "reference_diameter_px":
            round(reference_diameter, 3),

        "narrowing_percentage":
            round(float(narrowing), 2),

        "severity":
            severity,

        "measurement_status":
            status
    }


# ============================================================
# 8. ADD UNMEASURABLE IMAGE
# ============================================================

def add_unmeasurable_row(
    results,
    image,
    syntax_image,
    status
):

    results.append({

        "image": image,

        "syntax_image": syntax_image,

        "candidate_id": np.nan,

        "class_id": np.nan,

        "confidence": np.nan,

        "x1": np.nan,
        "y1": np.nan,
        "x2": np.nan,
        "y2": np.nan,

        **not_measurable(status)
    })


# ============================================================
# 9. MAIN PIPELINE
# ============================================================

def main():

    print("\nStarting stenosis measurement pipeline...\n")

    # Check required paths

    required_paths = [
        MAPPING_FILE,
        VESSEL_DIR,
        CENTERLINE_DIR,
        YOLO_DIR
    ]

    for path in required_paths:

        if not path.exists():

            raise FileNotFoundError(
                f"Required path not found: {path}"
            )

    # Load exact image mapping

    mapping = pd.read_csv(
        MAPPING_FILE
    )

    required_columns = {
        "stenosis_image",
        "syntax_image"
    }

    if not required_columns.issubset(mapping.columns):

        raise ValueError(
            "Mapping CSV must contain "
            "stenosis_image and syntax_image columns"
        )

    mapping = mapping.drop_duplicates(
        subset=["stenosis_image"],
        keep="first"
    )

    mapping_dict = dict(
        zip(
            mapping["stenosis_image"].astype(str),
            mapping["syntax_image"].astype(str)
        )
    )

    # Load YOLO label files

    label_files = sorted(
        YOLO_DIR.glob("*.txt"),
        key=lambda p: (
            (0, int(p.stem))
            if p.stem.isdigit()
            else (1, p.stem)
        )
    )

    print("YOLO label files:", len(label_files))

    print(
        "Exact image mappings:",
        len(mapping_dict)
    )

    results = []

    # --------------------------------------------------------
    # PROCESS EACH IMAGE
    # --------------------------------------------------------

    for label_file in label_files:

        stenosis_image = (
            label_file.stem + ".png"
        )

        # Check matching syntax image

        if stenosis_image not in mapping_dict:

            add_unmeasurable_row(
                results,
                stenosis_image,
                "",
                "No matching syntax image"
            )

            continue

        syntax_image = mapping_dict[
            stenosis_image
        ]

        # Load vessel and centerline masks

        vessel = read_mask(
            VESSEL_DIR / syntax_image
        )

        centerline = read_mask(
            CENTERLINE_DIR / syntax_image
        )

        if vessel is None or centerline is None:

            add_unmeasurable_row(
                results,
                stenosis_image,
                syntax_image,
                "Missing vessel or centerline mask"
            )

            continue

        if vessel.shape != centerline.shape:

            add_unmeasurable_row(
                results,
                stenosis_image,
                syntax_image,
                "Mask dimension mismatch"
            )

            continue

        if not np.any(vessel):

            add_unmeasurable_row(
                results,
                stenosis_image,
                syntax_image,
                "Empty vessel mask"
            )

            continue

        if not np.any(centerline):

            add_unmeasurable_row(
                results,
                stenosis_image,
                syntax_image,
                "Empty centerline"
            )

            continue

        # Distance transform

        distance_map = distance_transform_edt(
            vessel
        )

        # Detect branch points once per image

        branchpoints = get_branchpoint_mask(
            centerline
        )

        height, width = vessel.shape

        # Read YOLO detections

        with open(
            label_file,
            "r",
            encoding="utf-8"
        ) as file:

            lines = file.readlines()

        detection_count = 0

        for index, line in enumerate(lines):

            values = line.strip().split()

            if len(values) < 5:
                continue

            try:

                class_id = int(
                    float(values[0])
                )

                xc, yc, bw, bh = map(
                    float,
                    values[1:5]
                )

                confidence = (
                    float(values[5])
                    if len(values) >= 6
                    else np.nan
                )

            except ValueError:

                continue

            # YOLO normalized xywh to pixel xyxy

            x1 = int(
                (xc - bw / 2.0) * width
            )

            y1 = int(
                (yc - bh / 2.0) * height
            )

            x2 = int(
                (xc + bw / 2.0) * width
            )

            y2 = int(
                (yc + bh / 2.0) * height
            )

            bbox = (
                x1,
                y1,
                x2,
                y2
            )

            # Branch-junction screening

            if has_branch_junction(
                branchpoints,
                bbox
            ):

                measurement = not_measurable(
                    "Branch junction - manual review"
                )

            else:

                measurement = measure_candidate(
                    vessel,
                    centerline,
                    distance_map,
                    bbox
                )

            # Store result

            results.append({

                "image": stenosis_image,

                "syntax_image": syntax_image,

                "candidate_id": index + 1,

                "class_id": class_id,

                "confidence": confidence,

                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,

                **measurement
            })

            detection_count += 1

        print(
            f"Processed {stenosis_image} "
            f"using {syntax_image}: "
            f"{detection_count} detections"
        )

    # --------------------------------------------------------
    # SAVE REPORT
    # --------------------------------------------------------

    if not results:

        print("No results generated.")

        return

    df = pd.DataFrame(results)

    df.to_csv(
        OUTPUT_CSV,
        index=False
    )

    print("\n===================================")
    print("MEASUREMENT PIPELINE COMPLETED")
    print("===================================")

    print(
        "\nTotal report rows:",
        len(df)
    )

    print("\nMeasurement status:")

    print(
        df["measurement_status"].value_counts(
            dropna=False
        )
    )

    print("\nSeverity distribution:")

    print(
        df["severity"].value_counts(
            dropna=False
        )
    )

    print("\nFirst 10 results:")

    print(
        df.head(10).to_string(index=False)
    )

    print("\nCSV saved at:")

    print(OUTPUT_CSV)

    print(
        "\nWARNING: These are experimental pixel-based "
        "estimates, not clinically validated measurements. "
        "The nearby reference selection does not guarantee "
        "same-branch anatomical tracing. Do not use these "
        "values for clinical diagnosis."
    )


# ============================================================
# 10. RUN
# ============================================================

if __name__ == "__main__":

    main()
