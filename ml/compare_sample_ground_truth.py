
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
import matplotlib.pyplot as plt
from ultralytics import YOLO


PROJECT_ROOT = Path(
    "/content/drive/MyDrive/artery_project/Artery_Project"
)

sys.path.insert(0, str(PROJECT_ROOT / "ml"))

from unet_model import UNet
from attention_unet_model import AttentionUNet


def load_model(model_class, checkpoint_path, device):
    model = model_class().to(device)

    checkpoint = torch.load(
        checkpoint_path,
        map_location=device,
        weights_only=True
    )

    if isinstance(checkpoint, dict):
        checkpoint = checkpoint.get(
            "model_state_dict",
            checkpoint.get("state_dict", checkpoint)
        )

    model.load_state_dict(checkpoint)
    model.eval()

    return model


def predict_mask(model, image_tensor, threshold=0.3):
    with torch.no_grad():
        logits = model(image_tensor)
        probability = torch.sigmoid(logits)

    mask = (
        probability.squeeze().cpu().numpy() >= threshold
    ).astype(np.uint8)

    return mask


def read_yolo_ground_truth(label_path, image_width, image_height):
    boxes = []

    with open(label_path, "r") as file:
        for line in file:
            values = line.strip().split()

            if len(values) != 5:
                continue

            class_id, xc, yc, w, h = map(float, values)

            x1 = int((xc - w / 2) * image_width)
            y1 = int((yc - h / 2) * image_height)
            x2 = int((xc + w / 2) * image_width)
            y2 = int((yc + h / 2) * image_height)

            boxes.append((x1, y1, x2, y2))

    return boxes


def draw_boxes(image, boxes, color, labels=None):
    result = image.copy()

    for i, (x1, y1, x2, y2) in enumerate(boxes):
        cv2.rectangle(
            result,
            (x1, y1),
            (x2, y2),
            color,
            2
        )

        label = labels[i] if labels else "Stenosis"

        cv2.putText(
            result,
            label,
            (x1, max(15, y1 - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            1
        )

    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="1.png")
    args = parser.parse_args()

    image_name = args.image
    image_stem = Path(image_name).stem

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print("Device:", device)
    print("Selected image:", image_name)

    image_path = (
        PROJECT_ROOT
        / "data/processed/stenosis/test/images"
        / image_name
    )

    mask_path = (
        PROJECT_ROOT
        / "data/processed/stenosis/test/masks"
        / image_name
    )

    yolo_image_path = (
        PROJECT_ROOT
        / "data/yolo_stenosis/images/test"
        / image_name
    )

    label_path = (
        PROJECT_ROOT
        / "data/yolo_stenosis/labels/test"
        / f"{image_stem}.txt"
    )

    required_files = [
        image_path,
        mask_path,
        yolo_image_path,
        label_path
    ]

    for path in required_files:
        if not path.exists():
            raise FileNotFoundError(
                f"Required file not found: {path}"
            )

    original = cv2.imread(
        str(image_path),
        cv2.IMREAD_GRAYSCALE
    )

    gt_mask = cv2.imread(
        str(mask_path),
        cv2.IMREAD_GRAYSCALE
    )

    if original is None or gt_mask is None:
        raise ValueError("Unable to read image or mask")

    original_resized = cv2.resize(
        original,
        (256, 256),
        interpolation=cv2.INTER_AREA
    )

    gt_mask = cv2.resize(
        gt_mask,
        (256, 256),
        interpolation=cv2.INTER_NEAREST
    )

    gt_mask = (gt_mask > 127).astype(np.uint8)

    image_tensor = torch.from_numpy(
        original_resized.astype(np.float32) / 255.0
    ).unsqueeze(0).unsqueeze(0).to(device)

    unet_path = (
        PROJECT_ROOT / "outputs/models/unet_best copy.pth"
    )

    attention_path = (
        PROJECT_ROOT / "outputs/models/attention_unet_best copy.pth"
    )

    yolo_path = (
        PROJECT_ROOT
        / "outputs/stenosis_yolo/models/stenosis_yolo26n_best.pt"
    )

    unet = load_model(UNet, unet_path, device)
    print("Baseline U-Net loaded successfully")

    attention_unet = load_model(
        AttentionUNet,
        attention_path,
        device
    )
    print("Attention U-Net loaded successfully")

    unet_mask = predict_mask(unet, image_tensor)
    attention_mask = predict_mask(
        attention_unet,
        image_tensor
    )

    yolo = YOLO(str(yolo_path))

    yolo_result = yolo.predict(
        source=str(yolo_image_path),
        conf=0.25,
        imgsz=640,
        device=0 if device.type == "cuda" else "cpu",
        verbose=False
    )[0]

    yolo_original = cv2.imread(str(yolo_image_path))

    if yolo_original is None:
        raise ValueError("Unable to read YOLO image")

    height, width = yolo_original.shape[:2]

    gt_boxes = read_yolo_ground_truth(
        label_path,
        width,
        height
    )

    gt_yolo_image = draw_boxes(
        yolo_original,
        gt_boxes,
        (0, 255, 0)
    )

    pred_boxes = []
    pred_labels = []

    for box in yolo_result.boxes:
        x1, y1, x2, y2 = map(
            int,
            box.xyxy[0].cpu().numpy()
        )

        confidence = float(box.conf[0])

        pred_boxes.append((x1, y1, x2, y2))
        pred_labels.append(
            f"Stenosis {confidence:.2f}"
        )

    pred_yolo_image = draw_boxes(
        yolo_original,
        pred_boxes,
        (255, 0, 0),
        pred_labels
    )

    fig, axes = plt.subplots(
        2,
        3,
        figsize=(16, 10)
    )

    axes[0, 0].imshow(
        original_resized,
        cmap="gray"
    )
    axes[0, 0].set_title("Original Image")

    axes[0, 1].imshow(
        gt_mask,
        cmap="gray",
        vmin=0,
        vmax=1
    )
    axes[0, 1].set_title("Ground Truth Mask")

    axes[0, 2].imshow(
        unet_mask,
        cmap="gray",
        vmin=0,
        vmax=1
    )
    axes[0, 2].set_title("Baseline U-Net")

    axes[1, 0].imshow(
        attention_mask,
        cmap="gray",
        vmin=0,
        vmax=1
    )
    axes[1, 0].set_title("Attention U-Net")

    axes[1, 1].imshow(
        cv2.cvtColor(
            gt_yolo_image,
            cv2.COLOR_BGR2RGB
        )
    )
    axes[1, 1].set_title(
        f"Ground Truth YOLO ({len(gt_boxes)} boxes)"
    )

    axes[1, 2].imshow(
        cv2.cvtColor(
            pred_yolo_image,
            cv2.COLOR_BGR2RGB
        )
    )
    axes[1, 2].set_title(
        f"YOLO26n ({len(pred_boxes)} detections)"
    )

    for ax in axes.flat:
        ax.axis("off")

    plt.suptitle(
        f"Ground Truth Comparison: {image_name}",
        fontsize=16
    )

    plt.tight_layout()

    output_dir = (
        PROJECT_ROOT
        / "outputs/pipeline_testing/ground_truth_comparison"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        output_dir
        / f"comparison_{image_stem}.png"
    )

    plt.savefig(
        output_path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close()

    print("\nGROUND TRUTH COMPARISON")
    print("----------------------------")
    print("Image:", image_name)
    print("Ground Truth mask pixels:", int(gt_mask.sum()))
    print("U-Net predicted pixels:", int(unet_mask.sum()))
    print("Attention U-Net predicted pixels:", int(attention_mask.sum()))
    print("Ground Truth YOLO boxes:", len(gt_boxes))
    print("Predicted YOLO boxes:", len(pred_boxes))
    print("Visualization saved:", output_path)


if __name__ == "__main__":
    main()
