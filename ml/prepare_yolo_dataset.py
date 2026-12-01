
from pathlib import Path
from collections import defaultdict
import json
import csv
import shutil

import cv2


# =====================================================
# 1. PROJECT PATHS
# =====================================================

ROOT = Path(__file__).resolve().parent.parent

SOURCE_ROOT = (
    ROOT / "Dataset" / "arcade" / "arcade" / "stenosis"
)

OUTPUT_ROOT = ROOT / "data" / "yolo_stenosis"

SPLITS = ["train", "val", "test"]

STENOSIS_CATEGORY_ID = 26

CLASS_ID = 0


# =====================================================
# 2. CONVERT COCO BOUNDING BOX TO YOLO FORMAT
# =====================================================

def get_annotation_bbox(annotation):

    bbox = annotation.get("bbox")

    # COCO format: [x_min, y_min, width, height]
    if bbox is not None and len(bbox) == 4:

        x, y, w, h = map(float, bbox)

        if w > 0 and h > 0:
            return x, y, w, h

    # Fallback: calculate bounding box from polygons.
    segmentation = annotation.get("segmentation", [])

    if not isinstance(segmentation, list):
        return None

    all_x = []
    all_y = []

    for polygon in segmentation:

        if not isinstance(polygon, list) or len(polygon) < 6:
            continue

        xs = polygon[0::2]
        ys = polygon[1::2]

        all_x.extend(xs)
        all_y.extend(ys)

    if not all_x or not all_y:
        return None

    x1 = min(all_x)
    y1 = min(all_y)
    x2 = max(all_x)
    y2 = max(all_y)

    return (
        float(x1),
        float(y1),
        float(x2 - x1),
        float(y2 - y1)
    )


def coco_to_yolo(annotation, image_width, image_height):

    bbox = get_annotation_bbox(annotation)

    if bbox is None:
        return None

    x, y, w, h = bbox

    # Clip coordinates to image boundaries.
    x1 = max(0.0, min(x, image_width))
    y1 = max(0.0, min(y, image_height))
    x2 = max(0.0, min(x + w, image_width))
    y2 = max(0.0, min(y + h, image_height))

    w = x2 - x1
    h = y2 - y1

    if w <= 0 or h <= 0:
        return None

    # Normalize coordinates between 0 and 1.
    x_center = ((x1 + x2) / 2) / image_width
    y_center = ((y1 + y2) / 2) / image_height

    normalized_width = w / image_width
    normalized_height = h / image_height

    return (
        CLASS_ID,
        x_center,
        y_center,
        normalized_width,
        normalized_height
    )


# =====================================================
# 3. PREPARE EACH DATASET SPLIT
# =====================================================

def prepare_split(split):

    print(f"\nPreparing {split.upper()} dataset...")

    split_root = SOURCE_ROOT / split

    image_dir = split_root / "images"

    annotation_file = (
        split_root / "annotations" / f"{split}.json"
    )

    if not image_dir.exists():
        raise FileNotFoundError(
            f"Image directory not found: {image_dir}"
        )

    if not annotation_file.exists():
        raise FileNotFoundError(
            f"Annotation file not found: {annotation_file}"
        )

    with open(annotation_file, "r", encoding="utf-8") as file:
        coco = json.load(file)

    categories = coco.get("categories", [])

    target_categories = [
        c for c in categories
        if c["id"] == STENOSIS_CATEGORY_ID
    ]

    if not target_categories:
        raise ValueError(
            f"Category ID {STENOSIS_CATEGORY_ID} "
            f"not found in {annotation_file}"
        )

    print("Target category:", target_categories[0])

    # Group annotations by image ID.
    annotations_by_image = defaultdict(list)

    for annotation in coco.get("annotations", []):

        if annotation["category_id"] == STENOSIS_CATEGORY_ID:

            annotations_by_image[
                annotation["image_id"]
            ].append(annotation)

    # Output directories.
    output_images = OUTPUT_ROOT / "images" / split
    output_labels = OUTPUT_ROOT / "labels" / split

    output_images.mkdir(parents=True, exist_ok=True)
    output_labels.mkdir(parents=True, exist_ok=True)

    image_count = 0
    positive_images = 0
    negative_images = 0
    box_count = 0
    skipped_boxes = 0

    for image_info in coco.get("images", []):

        image_id = image_info["id"]
        filename = image_info["file_name"]

        source_image = image_dir / filename

        if not source_image.is_file():
            raise FileNotFoundError(
                f"Image referenced in JSON not found: {source_image}"
            )

        image = cv2.imread(str(source_image))

        if image is None:
            raise RuntimeError(
                f"Cannot read image: {source_image}"
            )

        image_height, image_width = image.shape[:2]

        # Prepare YOLO label lines.
        label_lines = []

        for annotation in annotations_by_image[image_id]:

            yolo_box = coco_to_yolo(
                annotation,
                image_width,
                image_height
            )

            if yolo_box is None:
                skipped_boxes += 1
                continue

            class_id, xc, yc, bw, bh = yolo_box

            label_lines.append(
                f"{class_id} "
                f"{xc:.6f} "
                f"{yc:.6f} "
                f"{bw:.6f} "
                f"{bh:.6f}"
            )

        image_name = Path(filename).name
        image_stem = Path(image_name).stem

        # Copy original image.
        destination_image = output_images / image_name

        shutil.copy2(
            source_image,
            destination_image
        )

        # Create label file.
        label_file = output_labels / f"{image_stem}.txt"

        with open(
            label_file,
            "w",
            encoding="utf-8"
        ) as file:

            file.write("\n".join(label_lines))

        image_count += 1

        if label_lines:
            positive_images += 1
            box_count += len(label_lines)
        else:
            negative_images += 1

        if image_count % 100 == 0:
            print(
                f"Processed {image_count} images..."
            )

    print(f"{split.upper()} completed.")
    print("Images:", image_count)
    print("Images with stenosis:", positive_images)
    print("Images without stenosis:", negative_images)
    print("Bounding boxes:", box_count)
    print("Skipped invalid boxes:", skipped_boxes)

    return {
        "split": split,
        "images": image_count,
        "positive_images": positive_images,
        "negative_images": negative_images,
        "bounding_boxes": box_count,
        "skipped_boxes": skipped_boxes
    }


# =====================================================
# 4. CREATE YOLO DATASET CONFIGURATION
# =====================================================

def create_dataset_yaml():

    yaml_path = OUTPUT_ROOT / "dataset.yaml"

    # Use forward slashes in the absolute Windows path.
    dataset_path = OUTPUT_ROOT.resolve().as_posix()

    content = f"""path: "{dataset_path}"

train: images/train
val: images/val
test: images/test

names:
  0: stenosis
"""

    with open(
        yaml_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(content)

    print("\nYOLO configuration saved:", yaml_path)


# =====================================================
# 5. MAIN
# =====================================================

def main():

    print("=" * 60)
    print("ARCADE COCO TO YOLO DATASET CONVERSION")
    print("=" * 60)

    print("Project:", ROOT)
    print("Source:", SOURCE_ROOT)
    print("Output:", OUTPUT_ROOT)

    if not SOURCE_ROOT.exists():
        raise FileNotFoundError(
            f"ARCADE stenosis folder not found: {SOURCE_ROOT}"
        )

    OUTPUT_ROOT.mkdir(
        parents=True,
        exist_ok=True
    )

    summaries = []

    for split in SPLITS:

        summary = prepare_split(split)
        summaries.append(summary)

    # Save split summary.
    summary_file = OUTPUT_ROOT / "dataset_summary.csv"

    with open(
        summary_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(summaries[0].keys())
        )

        writer.writeheader()
        writer.writerows(summaries)

    create_dataset_yaml()

    print("\n" + "=" * 60)
    print("YOLO DATASET PREPARATION COMPLETED")
    print("=" * 60)

    print("Output folder:", OUTPUT_ROOT)
    print("Summary:", summary_file)


if __name__ == "__main__":
    main()
