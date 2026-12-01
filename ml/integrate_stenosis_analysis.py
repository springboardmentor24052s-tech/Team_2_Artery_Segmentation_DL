
from pathlib import Path
import csv
import cv2
import numpy as np
import hashlib
import pandas as pd


# --------------------------------------------------
# Project paths
# --------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent

YOLO_LABELS = (
    ROOT / "outputs" / "stenosis_yolo" / "localization" / "labels"
)

STENOSIS_IMAGE_DIR = (
    ROOT / "data" / "processed" / "stenosis" / "test" / "images"
)

SYNTAX_ORIGINAL_DIR = (
    ROOT / "Dataset" / "arcade" / "arcade" / "syntax"
)

VESSEL_ROOT = ROOT / "data" / "processed" / "syntax_structures"
CENTERLINE_ROOT = ROOT / "data" / "processed" / "syntax_centerlines"

MAPPING_CSV = (
    ROOT / "outputs" / "stenosis_analysis" / "exact_image_mapping.csv"
)

OUTPUT_DIR = ROOT / "outputs" / "stenosis_analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Preserve the previous report
OUTPUT_CSV = OUTPUT_DIR / "integrated_stenosis_report_v2.csv"


# --------------------------------------------------
# Helper: calculate MD5 hash of grayscale image
# --------------------------------------------------
def image_hash(image):
    return hashlib.md5(image.tobytes()).hexdigest()


# --------------------------------------------------
# Helper: load grayscale image
# --------------------------------------------------
def load_image(path):
    if not path.exists():
        return None

    return cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)


# --------------------------------------------------
# Helper: resolve the correct syntax split
# using the exact image hash
# --------------------------------------------------
def resolve_syntax_split(syntax_image, expected_hash):

    matching_splits = []

    for split in ["train", "val", "test"]:

        original_path = (
            SYNTAX_ORIGINAL_DIR
            / split
            / "images"
            / syntax_image
        )

        original = load_image(original_path)

        if original is None:
            continue

        if image_hash(original) == expected_hash:
            matching_splits.append(split)

    if len(matching_splits) == 1:
        return matching_splits[0], "Verified"

    if len(matching_splits) > 1:
        return "", "Multiple matching splits"

    return "", "Syntax hash could not be verified"


# --------------------------------------------------
# Read exact image mapping
# --------------------------------------------------
if not MAPPING_CSV.exists():
    raise FileNotFoundError(
        f"Mapping CSV not found: {MAPPING_CSV}"
    )

mapping_df = pd.read_csv(MAPPING_CSV)

required_columns = {
    "stenosis_image",
    "syntax_image",
    "image_hash"
}

if not required_columns.issubset(mapping_df.columns):
    raise ValueError(
        f"Mapping CSV must contain: {required_columns}"
    )


# --------------------------------------------------
# Build verified mapping dictionary
# --------------------------------------------------
verified_mapping = {}

for _, mapping_row in mapping_df.iterrows():

    stenosis_image = str(mapping_row["stenosis_image"])
    syntax_image = str(mapping_row["syntax_image"])
    expected_hash = str(mapping_row["image_hash"])

    split, status = resolve_syntax_split(
        syntax_image,
        expected_hash
    )

    verified_mapping[stenosis_image] = {
        "syntax_image": syntax_image,
        "split": split,
        "mapping_status": status
    }


print("Verified mapping entries:", len(verified_mapping))

verified_count = sum(
    item["mapping_status"] == "Verified"
    for item in verified_mapping.values()
)

print("Successfully verified splits:", verified_count)


# --------------------------------------------------
# Helper: count pixels inside candidate box
# --------------------------------------------------
def count_pixels(mask, x1, y1, x2, y2):

    if mask is None:
        return ""

    height, width = mask.shape

    x1 = max(0, min(width, x1))
    x2 = max(0, min(width, x2))
    y1 = max(0, min(height, y1))
    y2 = max(0, min(height, y2))

    if x2 <= x1 or y2 <= y1:
        return 0

    region = mask[y1:y2, x1:x2]

    return int(np.count_nonzero(region))


# --------------------------------------------------
# Process YOLO detections
# --------------------------------------------------
if not YOLO_LABELS.exists():
    raise FileNotFoundError(
        f"YOLO labels folder not found: {YOLO_LABELS}"
    )

label_files = sorted(YOLO_LABELS.glob("*.txt"))

print("\nYOLO label files found:", len(label_files))

rows = []

for label_path in label_files:

    stenosis_image = label_path.stem + ".png"

    # Use stenosis image dimensions for YOLO coordinates
    stenosis_path = STENOSIS_IMAGE_DIR / stenosis_image
    stenosis_img = load_image(stenosis_path)

    if stenosis_img is None:
        print("Missing stenosis image:", stenosis_image)
        continue

    image_height, image_width = stenosis_img.shape

    # Resolve corresponding syntax image
    mapping = verified_mapping.get(stenosis_image)

    syntax_image = ""
    split = ""
    mapping_status = "No verified image match"

    vessel_mask = None
    centerline_mask = None

    if mapping is not None:

        syntax_image = mapping["syntax_image"]
        split = mapping["split"]
        mapping_status = mapping["mapping_status"]

        if mapping_status == "Verified":

            vessel_path = (
                VESSEL_ROOT
                / split
                / "labels"
                / syntax_image
            )

            centerline_path = (
                CENTERLINE_ROOT
                / split
                / "masks"
                / syntax_image
            )

            vessel_mask = load_image(vessel_path)
            centerline_mask = load_image(centerline_path)

            # Check mask dimensions
            if vessel_mask is not None:
                if vessel_mask.shape != stenosis_img.shape:
                    vessel_mask = None
                    mapping_status = "Vessel mask dimension mismatch"

            if centerline_mask is not None:
                if centerline_mask.shape != stenosis_img.shape:
                    centerline_mask = None
                    mapping_status = "Centerline dimension mismatch"

    # Read YOLO detection labels
    with open(label_path, "r", encoding="utf-8") as file:
        detection_lines = file.readlines()

    for candidate_index, line in enumerate(
        detection_lines, start=1
    ):

        values = line.strip().split()

        if len(values) < 5:
            continue

        class_id = int(float(values[0]))
        x_center = float(values[1])
        y_center = float(values[2])
        box_width = float(values[3])
        box_height = float(values[4])

        confidence = (
            float(values[5]) if len(values) >= 6 else ""
        )

        # Convert normalized YOLO coordinates to pixels
        x_center_px = x_center * image_width
        y_center_px = y_center * image_height

        box_width_px = box_width * image_width
        box_height_px = box_height * image_height

        x1 = int(x_center_px - box_width_px / 2)
        y1 = int(y_center_px - box_height_px / 2)

        x2 = int(x_center_px + box_width_px / 2)
        y2 = int(y_center_px + box_height_px / 2)

        # Count pixels only for verified corresponding masks
        if mapping_status == "Verified" and vessel_mask is not None:
            vessel_pixels = count_pixels(
                vessel_mask, x1, y1, x2, y2
            )
        else:
            vessel_pixels = ""

        if mapping_status == "Verified" and centerline_mask is not None:
            centerline_pixels = count_pixels(
                centerline_mask, x1, y1, x2, y2
            )
        else:
            centerline_pixels = ""

        rows.append({

            "image": stenosis_image,
            "syntax_image": syntax_image,
            "mask_split": split,
            "mapping_status": mapping_status,

            "candidate_id": candidate_index,
            "class_id": class_id,
            "confidence": confidence,

            "x1_px": x1,
            "y1_px": y1,
            "x2_px": x2,
            "y2_px": y2,

            "box_width_px": round(box_width_px, 2),
            "box_height_px": round(box_height_px, 2),

            "vessel_pixels_in_box": vessel_pixels,
            "centerline_pixels_in_box": centerline_pixels,

            "estimated_narrowing_percent": "",
            "severity_class": "Not estimated",

            "note": (
                "Local reference and stenotic lumen diameters "
                "require separate validated measurement. "
                "This report does not provide a clinical severity grade."
            )
        })


# --------------------------------------------------
# Save corrected report
# --------------------------------------------------
if rows:

    fieldnames = list(rows[0].keys())

    with open(
        OUTPUT_CSV,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rows)

    result_df = pd.DataFrame(rows)

    print("\nIntegration completed.")
    print("Total candidates:", len(result_df))
    print("Report:", OUTPUT_CSV)

    print("\nMapping status:")
    print(result_df["mapping_status"].value_counts())

    print("\nVessel pixels summary:")
    print(
        pd.to_numeric(
            result_df["vessel_pixels_in_box"],
            errors="coerce"
        ).describe()
    )

    print("\nCenterline pixels summary:")
    print(
        pd.to_numeric(
            result_df["centerline_pixels_in_box"],
            errors="coerce"
        ).describe()
    )

else:
    print("No YOLO detections found.")
