
from pathlib import Path
import argparse
import csv

import cv2
import numpy as np
import torch

from attention_unet_model import AttentionUNet


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

DATA_ROOT = ROOT / "data" / "processed" / "stenosis"
MODEL_DIR = ROOT / "outputs" / "models"

# Prefer the best checkpoint.
CHECKPOINT_CANDIDATES = [
    MODEL_DIR / "attention_unet_best.pth",
    MODEL_DIR / "attention_unet_best copy.pth",
]

IMAGE_SIZE = 256
THRESHOLD = 0.3

# Keep small regions initially. We can review and tune later.
MIN_CANDIDATE_AREA = 3

# Extra pixels around each candidate crop.
CROP_MARGIN = 20

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


# ============================================================
# 2. FIND MODEL CHECKPOINT
# ============================================================

def find_checkpoint():

    for path in CHECKPOINT_CANDIDATES:
        if path.exists():
            return path

    raise FileNotFoundError(
        "Attention U-Net checkpoint not found.\n"
        "Expected one of:\n"
        + "\n".join(str(p) for p in CHECKPOINT_CANDIDATES)
    )


# ============================================================
# 3. LOAD TRAINED ATTENTION U-NET
# ============================================================

def load_model():

    checkpoint_path = find_checkpoint()

    print("\nLoading Attention U-Net...")
    print("Checkpoint:", checkpoint_path)
    print("Device:", DEVICE)

    model = AttentionUNet().to(DEVICE)

    checkpoint = torch.load(
        checkpoint_path,
        map_location=DEVICE
    )

    if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
        state_dict = checkpoint["model_state_dict"]

    elif isinstance(checkpoint, dict) and "state_dict" in checkpoint:
        state_dict = checkpoint["state_dict"]

    else:
        state_dict = checkpoint

    model.load_state_dict(state_dict)
    model.eval()

    print("Model loaded successfully.")

    return model


# ============================================================
# 4. IMAGE PREPROCESSING
# ============================================================

def preprocess_image(image_path):

    image = cv2.imread(
        str(image_path),
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:
        raise RuntimeError(
            f"Unable to read image: {image_path}"
        )

    # Same preprocessing as Attention U-Net evaluation.
    resized = cv2.resize(
        image,
        (IMAGE_SIZE, IMAGE_SIZE),
        interpolation=cv2.INTER_AREA
    )

    normalized = resized.astype(
        np.float32
    ) / 255.0

    tensor = torch.from_numpy(
        normalized
    ).unsqueeze(0).unsqueeze(0)

    return resized, tensor.to(DEVICE)


# ============================================================
# 5. GENERATE STENOSIS PROBABILITY MAP
# ============================================================

def predict_probability(model, image_tensor):

    with torch.inference_mode():

        logits = model(image_tensor)

        probabilities = torch.sigmoid(logits)

    probability_map = (
        probabilities[0, 0]
        .cpu()
        .numpy()
    )

    return probability_map


# ============================================================
# 6. EXTRACT CONNECTED CANDIDATE REGIONS
# ============================================================

def extract_candidates(probability_map):

    binary_mask = (
        probability_map >= THRESHOLD
    ).astype(np.uint8)

    number, labels, stats, centroids = (
        cv2.connectedComponentsWithStats(
            binary_mask,
            connectivity=8
        )
    )

    candidates = []

    # Label 0 represents background.
    for label_id in range(1, number):

        x = int(stats[label_id, cv2.CC_STAT_LEFT])
        y = int(stats[label_id, cv2.CC_STAT_TOP])

        width = int(stats[label_id, cv2.CC_STAT_WIDTH])
        height = int(stats[label_id, cv2.CC_STAT_HEIGHT])

        area = int(stats[label_id, cv2.CC_STAT_AREA])

        if area < MIN_CANDIDATE_AREA:
            continue

        component_mask = (
            labels == label_id
        )

        candidate_probabilities = probability_map[
            component_mask
        ]

        candidates.append({
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "area": area,
            "centroid_x": float(centroids[label_id][0]),
            "centroid_y": float(centroids[label_id][1]),
            "mean_probability": float(
                np.mean(candidate_probabilities)
            ),
            "max_probability": float(
                np.max(candidate_probabilities)
            ),
            "mask": component_mask.astype(np.uint8)
        })

    return candidates, binary_mask


# ============================================================
# 7. SAVE CANDIDATE CROPS AND VISUALIZATION
# ============================================================

def save_candidate_outputs(
    image,
    probability_map,
    candidates,
    image_name,
    output_dirs
):

    stem = Path(image_name).stem

    height, width = image.shape

    overlay = cv2.cvtColor(
        image,
        cv2.COLOR_GRAY2BGR
    )

    # Combine all accepted candidates into one mask.
    combined_mask = np.zeros(
        (height, width),
        dtype=np.uint8
    )

    for index, candidate in enumerate(candidates, start=1):

        x = candidate["x"]
        y = candidate["y"]
        w = candidate["width"]
        h = candidate["height"]

        candidate_mask = candidate["mask"]

        combined_mask[candidate_mask == 1] = 255

        # Crop coordinates with margin.
        x1 = max(0, x - CROP_MARGIN)
        y1 = max(0, y - CROP_MARGIN)

        x2 = min(width, x + w + CROP_MARGIN)
        y2 = min(height, y + h + CROP_MARGIN)

        image_crop = image[y1:y2, x1:x2]

        mask_crop = (
            candidate_mask[y1:y2, x1:x2] * 255
        ).astype(np.uint8)

        candidate_name = (
            f"{stem}_candidate_{index:02d}.png"
        )

        cv2.imwrite(
            str(output_dirs["crops"] / candidate_name),
            image_crop
        )

        cv2.imwrite(
            str(output_dirs["crop_masks"] /
                candidate_name.replace(".png", "_mask.png")),
            mask_crop
        )

        # Red bounding boxes for detected candidate regions.
        cv2.rectangle(
            overlay,
            (x, y),
            (x + w, y + h),
            (0, 0, 255),
            2
        )

        label = (
            f"C{index}: "
            f"{candidate['max_probability']:.2f}"
        )

        cv2.putText(
            overlay,
            label,
            (x, max(y - 5, 15)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (0, 255, 0),
            1
        )

    # Save entire-image probability map.
    probability_image = (
        probability_map * 255
    ).clip(0, 255).astype(np.uint8)

    cv2.imwrite(
        str(output_dirs["masks"] / f"{stem}_probability.png"),
        probability_image
    )

    cv2.imwrite(
        str(output_dirs["masks"] / f"{stem}_binary.png"),
        combined_mask
    )

    cv2.imwrite(
        str(output_dirs["visualizations"] /
            f"{stem}_candidates.png"),
        overlay
    )


# ============================================================
# 8. MAIN PIPELINE
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Extract stenosis candidate regions"
    )

    parser.add_argument(
        "--split",
        default="val",
        choices=["train", "val", "test"],
        help="Dataset split to process"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Number of images. Use 0 for all images."
    )

    args = parser.parse_args()

    image_dir = DATA_ROOT / args.split / "images"

    if not image_dir.exists():
        raise FileNotFoundError(
            f"Image directory not found: {image_dir}"
        )

    # Output directories.
    output_root = ROOT / "outputs" / "stenosis_candidates"

    output_dirs = {
        "masks": output_root / "masks",
        "crops": output_root / "crops",
        "crop_masks": output_root / "crop_masks",
        "visualizations": output_root / "visualizations",
    }

    for folder in output_dirs.values():
        folder.mkdir(
            parents=True,
            exist_ok=True
        )

    image_paths = sorted(
        [
            p for p in image_dir.iterdir()
            if p.suffix.lower() in [".png", ".jpg", ".jpeg"]
        ]
    )

    if args.limit > 0:
        image_paths = image_paths[:args.limit]

    if not image_paths:
        raise RuntimeError(
            f"No images found in {image_dir}"
        )

    print("=" * 60)
    print("STENOSIS CANDIDATE EXTRACTION")
    print("=" * 60)

    print("Split:", args.split)
    print("Total images:", len(image_paths))
    print("Threshold:", THRESHOLD)
    print("Minimum candidate area:", MIN_CANDIDATE_AREA)

    model = load_model()

    csv_path = output_root / "candidate_report.csv"

    report_rows = []

    total_candidates = 0

    for index, image_path in enumerate(image_paths, start=1):

        try:

            image, image_tensor = preprocess_image(
                image_path
            )

            probability_map = predict_probability(
                model,
                image_tensor
            )

            candidates, binary_mask = extract_candidates(
                probability_map
            )

            save_candidate_outputs(
                image,
                probability_map,
                candidates,
                image_path.name,
                output_dirs
            )

            if candidates:

                for candidate_index, candidate in enumerate(
                    candidates,
                    start=1
                ):

                    report_rows.append({
                        "image_name": image_path.name,
                        "split": args.split,
                        "candidate_id": candidate_index,
                        "x": candidate["x"],
                        "y": candidate["y"],
                        "width": candidate["width"],
                        "height": candidate["height"],
                        "area_pixels": candidate["area"],
                        "centroid_x": round(
                            candidate["centroid_x"], 2
                        ),
                        "centroid_y": round(
                            candidate["centroid_y"], 2
                        ),
                        "mean_probability": round(
                            candidate["mean_probability"], 4
                        ),
                        "max_probability": round(
                            candidate["max_probability"], 4
                        ),
                        "threshold": THRESHOLD,
                        "status": "candidate_found"
                    })

                total_candidates += len(candidates)

            else:

                report_rows.append({
                    "image_name": image_path.name,
                    "split": args.split,
                    "candidate_id": 0,
                    "x": "",
                    "y": "",
                    "width": "",
                    "height": "",
                    "area_pixels": 0,
                    "centroid_x": "",
                    "centroid_y": "",
                    "mean_probability": "",
                    "max_probability": "",
                    "threshold": THRESHOLD,
                    "status": "no_candidate"
                })

            print(
                f"[{index}/{len(image_paths)}] "
                f"{image_path.name}: "
                f"{len(candidates)} candidates"
            )

        except Exception as error:

            print(
                f"ERROR processing {image_path.name}: {error}"
            )

    # Save candidate report.
    fieldnames = [
        "image_name",
        "split",
        "candidate_id",
        "x",
        "y",
        "width",
        "height",
        "area_pixels",
        "centroid_x",
        "centroid_y",
        "mean_probability",
        "max_probability",
        "threshold",
        "status"
    ]

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(report_rows)

    print("\n" + "=" * 60)
    print("CANDIDATE EXTRACTION COMPLETED")
    print("=" * 60)

    print("Images processed:", len(image_paths))
    print("Total candidates:", total_candidates)
    print("Candidate report:", csv_path)
    print("Output folder:", output_root)


if __name__ == "__main__":
    main()
