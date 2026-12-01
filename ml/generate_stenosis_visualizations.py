from pathlib import Path
import cv2
import numpy as np

# --------------------------------------------------
# Project paths
# --------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent

IMAGE_DIR = ROOT / "data" / "processed" / "stenosis" / "test" / "images"
YOLO_LABEL_DIR = ROOT / "outputs" / "stenosis_yolo" / "localization" / "labels"

CENTERLINE_DIR = (
    ROOT / "data" / "processed" / "syntax_centerlines" / "test" / "masks"
)

VESSEL_MASK_DIR = (
    ROOT / "data" / "processed" / "syntax_structures" / "test" / "labels"
)

OUTPUT_DIR = ROOT / "outputs" / "stenosis_analysis" / "visualizations"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# Helper: find original image
# --------------------------------------------------
def find_image(image_id):
    """Find image by ID, regardless of extension."""

    for extension in [".png", ".jpg", ".jpeg"]:
        candidate = IMAGE_DIR / f"{image_id}{extension}"

        if candidate.exists():
            return candidate

    return None


# --------------------------------------------------
# Helper: load and resize mask
# --------------------------------------------------
def load_mask(path, target_size):
    """Load a binary mask and resize it to match the image."""

    if not path.exists():
        return None

    mask = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)

    if mask is None:
        return None

    width, height = target_size

    if mask.shape != (height, width):
        mask = cv2.resize(
            mask,
            (width, height),
            interpolation=cv2.INTER_NEAREST
        )

    return mask > 0


# --------------------------------------------------
# Generate stenosis visualizations
# --------------------------------------------------
label_files = sorted(YOLO_LABEL_DIR.glob("*.txt"))

print(f"YOLO label files found: {len(label_files)}")

images_saved = 0
detections_drawn = 0

for label_path in label_files:

    image_id = label_path.stem

    # ----------------------------------------------
    # Load original image
    # ----------------------------------------------
    image_path = find_image(image_id)

    if image_path is None:
        print(f"Original image not found: {image_id}")
        continue

    image = cv2.imread(str(image_path))

    if image is None:
        print(f"Could not read image: {image_path}")
        continue

    height, width = image.shape[:2]

    # ----------------------------------------------
    # Load centerline and vessel masks
    # ----------------------------------------------
    centerline_path = CENTERLINE_DIR / f"{image_id}.png"
    vessel_mask_path = VESSEL_MASK_DIR / f"{image_id}.png"

    centerline = load_mask(centerline_path, (width, height))
    vessel_mask = load_mask(vessel_mask_path, (width, height))

    # ----------------------------------------------
    # Vessel mask overlay: green
    # ----------------------------------------------
    if vessel_mask is not None:

        green_overlay = image.copy()
        green_overlay[vessel_mask] = (0, 255, 0)

        image = cv2.addWeighted(
            image,
            0.75,
            green_overlay,
            0.25,
            0
        )

    # ----------------------------------------------
    # Full centerline overlay: blue
    # OpenCV uses BGR color format
    # ----------------------------------------------
    if centerline is not None:
        image[centerline] = (255, 0, 0)

    # ----------------------------------------------
    # Read YOLO detections
    # ----------------------------------------------
    with open(label_path, "r", encoding="utf-8") as file:
        lines = file.readlines()

    candidate_number = 0

    for line in lines:

        values = line.strip().split()

        # Expected format:
        # class_id x_center y_center width height [confidence]
        if len(values) < 5:
            continue

        class_id = int(float(values[0]))

        x_center = float(values[1])
        y_center = float(values[2])
        box_width = float(values[3])
        box_height = float(values[4])

        confidence = (
            float(values[5])
            if len(values) >= 6
            else None
        )

        # ------------------------------------------
        # Convert normalized YOLO coordinates
        # into pixel coordinates
        # ------------------------------------------
        x_center_px = x_center * width
        y_center_px = y_center * height

        box_width_px = box_width * width
        box_height_px = box_height * height

        x1 = int(x_center_px - box_width_px / 2)
        y1 = int(y_center_px - box_height_px / 2)

        x2 = int(x_center_px + box_width_px / 2)
        y2 = int(y_center_px + box_height_px / 2)

        # ------------------------------------------
        # Keep bounding box inside image boundaries
        # ------------------------------------------
        x1 = max(0, min(width - 1, x1))
        y1 = max(0, min(height - 1, y1))

        x2 = max(0, min(width - 1, x2))
        y2 = max(0, min(height - 1, y2))

        if x2 <= x1 or y2 <= y1:
            continue

        candidate_number += 1
        detections_drawn += 1

        # ------------------------------------------
        # Highlight centerline inside candidate box
        # Yellow = centerline pixels inside box
        # ------------------------------------------
        if centerline is not None:

            candidate_region = centerline[y1:y2 + 1, x1:x2 + 1]

            image_region = image[y1:y2 + 1, x1:x2 + 1]

            # Yellow in OpenCV BGR format
            image_region[candidate_region] = (0, 255, 255)

        # ------------------------------------------
        # Draw YOLO bounding box: red
        # ------------------------------------------
        cv2.rectangle(
            image,
            (x1, y1),
            (x2, y2),
            (0, 0, 255),
            2
        )

        # ------------------------------------------
        # Candidate label and confidence
        # ------------------------------------------
        if confidence is not None:
            label = f"Candidate {candidate_number}: {confidence:.3f}"
        else:
            label = f"Candidate {candidate_number}"

        text_y = max(20, y1 - 8)

        cv2.putText(
            image,
            label,
            (x1, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (0, 0, 255),
            1,
            cv2.LINE_AA
        )

    # ----------------------------------------------
    # Save visualization
    # ----------------------------------------------
    output_path = OUTPUT_DIR / f"{image_id}_stenosis_visualization.jpg"

    success = cv2.imwrite(str(output_path), image)

    if success:
        images_saved += 1
    else:
        print(f"Failed to save: {output_path}")


# --------------------------------------------------
# Final summary
# --------------------------------------------------
print("\nVisualization generation completed.")
print(f"Images saved: {images_saved}")
print(f"Detections drawn: {detections_drawn}")
print(f"Output folder: {OUTPUT_DIR}")