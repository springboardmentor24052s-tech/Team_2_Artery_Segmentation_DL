
import sys
import csv
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO

ROOT = Path("/content/drive/MyDrive/artery_project/Artery_Project")
sys.path.insert(0, str(ROOT / "ml"))

from unet_model import UNet
from attention_unet_model import AttentionUNet

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
IMAGE_SIZE = 256
THRESHOLD = 0.3
YOLO_CONF = 0.25


def load_seg_model(cls, path):
    model = cls().to(DEVICE)
    state = torch.load(path, map_location=DEVICE, weights_only=True)

    if isinstance(state, dict):
        state = state.get(
            "model_state_dict",
            state.get("state_dict", state)
        )

    model.load_state_dict(state)
    model.eval()
    return model


def dice_iou(pred, gt):
    pred = pred.astype(bool)
    gt = gt.astype(bool)

    intersection = np.logical_and(pred, gt).sum()
    union = np.logical_or(pred, gt).sum()

    dice = (
        2 * intersection / (pred.sum() + gt.sum())
        if (pred.sum() + gt.sum()) > 0 else 1.0
    )

    iou = intersection / union if union > 0 else 1.0

    return float(dice), float(iou)


def predict_segmentation(model, image):
    resized = cv2.resize(
        image,
        (IMAGE_SIZE, IMAGE_SIZE),
        interpolation=cv2.INTER_AREA
    )

    tensor = torch.from_numpy(
        resized.astype(np.float32) / 255.0
    )[None, None].to(DEVICE)

    with torch.no_grad():
        probability = torch.sigmoid(model(tensor))

    return (
        probability.squeeze().cpu().numpy() >= THRESHOLD
    ).astype(np.uint8)


def read_yolo_labels(path, width, height):
    boxes = []

    for line in path.read_text().splitlines():
        values = line.split()

        if len(values) != 5:
            continue

        cls, xc, yc, bw, bh = map(float, values)

        boxes.append({
            "class": int(cls),
            "box": [
                (xc - bw / 2) * width,
                (yc - bh / 2) * height,
                (xc + bw / 2) * width,
                (yc + bh / 2) * height
            ]
        })

    return boxes


def box_iou(a, b):
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])

    intersection = max(0, x2-x1) * max(0, y2-y1)

    area_a = max(0, a[2]-a[0]) * max(0, a[3]-a[1])
    area_b = max(0, b[2]-b[0]) * max(0, b[3]-b[1])

    union = area_a + area_b - intersection

    return intersection / union if union > 0 else 0.0


def match_detections(gt_boxes, pred_boxes, threshold=0.5):
    matched = set()
    tp = 0

    for pred in pred_boxes:
        best_iou = 0
        best_index = None

        for i, gt in enumerate(gt_boxes):
            if i in matched:
                continue

            if pred["class"] != gt["class"]:
                continue

            score = box_iou(pred["box"], gt["box"])

            if score > best_iou:
                best_iou = score
                best_index = i

        if best_index is not None and best_iou >= threshold:
            tp += 1
            matched.add(best_index)

    fp = len(pred_boxes) - tp
    fn = len(gt_boxes) - tp

    return tp, fp, fn


def main():
    print("Device:", DEVICE)
    print("Loading trained models...")

    unet = load_seg_model(
        UNet,
        ROOT / "outputs/models/unet_best copy.pth"
    )

    attention = load_seg_model(
        AttentionUNet,
        ROOT / "outputs/models/attention_unet_best copy.pth"
    )

    yolo = YOLO(str(
        ROOT / "outputs/stenosis_yolo/models/stenosis_yolo26n_best.pt"
    ))

    image_dir = ROOT / "data/processed/stenosis/test/images"
    mask_dir = ROOT / "data/processed/stenosis/test/masks"

    yolo_image_dir = ROOT / "data/yolo_stenosis/images/test"
    yolo_label_dir = ROOT / "data/yolo_stenosis/labels/test"

    output_dir = ROOT / "outputs/pipeline_testing/e2e_run_20261127"
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []

    total_tp = 0
    total_fp = 0
    total_fn = 0

    image_paths = sorted(image_dir.glob("*.png"))

    print("Total segmentation images:", len(image_paths))

    for index, image_path in enumerate(image_paths, start=1):

        name = image_path.name
        mask_path = mask_dir / name
        yolo_image_path = yolo_image_dir / name
        label_path = yolo_label_dir / (image_path.stem + ".txt")

        if not all(p.exists() for p in [
            mask_path, yolo_image_path, label_path
        ]):
            print("Skipping missing pair:", name)
            continue

        image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        gt_mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)

        if image is None or gt_mask is None:
            print("Skipping unreadable image:", name)
            continue

        gt_mask = cv2.resize(
            gt_mask,
            (IMAGE_SIZE, IMAGE_SIZE),
            interpolation=cv2.INTER_NEAREST
        )

        gt_mask = (gt_mask > 127).astype(np.uint8)

        unet_pred = predict_segmentation(unet, image)
        attention_pred = predict_segmentation(attention, image)

        unet_dice, unet_iou = dice_iou(unet_pred, gt_mask)
        att_dice, att_iou = dice_iou(attention_pred, gt_mask)

        yolo_image = cv2.imread(str(yolo_image_path))
        height, width = yolo_image.shape[:2]

        gt_boxes = read_yolo_labels(
            label_path, width, height
        )

        prediction = yolo.predict(
            source=str(yolo_image_path),
            imgsz=640,
            conf=YOLO_CONF,
            iou=0.5,
            device=0 if DEVICE.type == "cuda" else "cpu",
            verbose=False
        )[0]

        pred_boxes = []

        if prediction.boxes is not None:
            for box, cls in zip(
                prediction.boxes.xyxy.cpu().numpy(),
                prediction.boxes.cls.cpu().numpy()
            ):
                pred_boxes.append({
                    "class": int(cls),
                    "box": box.tolist()
                })

        tp, fp, fn = match_detections(gt_boxes, pred_boxes)

        total_tp += tp
        total_fp += fp
        total_fn += fn

        results.append({
            "image": name,
            "unet_dice": unet_dice,
            "unet_iou": unet_iou,
            "attention_dice": att_dice,
            "attention_iou": att_iou,
            "gt_boxes": len(gt_boxes),
            "predicted_boxes": len(pred_boxes),
            "tp": tp,
            "fp": fp,
            "fn": fn
        })

        if index % 25 == 0:
            print(f"Processed {index}/{len(image_paths)} images")

    if not results:
        raise RuntimeError("No images were successfully evaluated.")

    csv_path = output_dir / "pipeline_test_results.csv"

    with open(csv_path, "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    precision = (
        total_tp / (total_tp + total_fp)
        if total_tp + total_fp else 0
    )

    recall = (
        total_tp / (total_tp + total_fn)
        if total_tp + total_fn else 0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    print("\n========== PIPELINE TEST SUMMARY ==========")
    print("Successfully evaluated:", len(results))

    print("\nBaseline U-Net")
    print("Mean Dice:", np.mean([r["unet_dice"] for r in results]))
    print("Mean IoU:", np.mean([r["unet_iou"] for r in results]))

    print("\nAttention U-Net")
    print("Mean Dice:", np.mean([r["attention_dice"] for r in results]))
    print("Mean IoU:", np.mean([r["attention_iou"] for r in results]))

    print("\nYOLO26n")
    print("TP:", total_tp)
    print("FP:", total_fp)
    print("FN:", total_fn)
    print("Precision:", precision)
    print("Recall:", recall)
    print("F1:", f1)

    print("\nCSV saved:", csv_path)


if __name__ == "__main__":
    main()
