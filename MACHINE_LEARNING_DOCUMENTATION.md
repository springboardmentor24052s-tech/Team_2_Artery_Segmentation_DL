# Machine Learning and Image Processing

## 1. Scope and warning

The local ML pipeline segments 2D grayscale angiography images and derives
experimental image-space geometry. It has not been clinically validated. It
does not provide diagnosis, calibrated confidence, physical vessel
measurements, or treatment recommendations.

## 2. Runtime models

The inference implementation is in `backend/app/services/segmentation.py`.
Both models accept one grayscale channel and return one logit channel. The
model architectures have three encoder stages with 16, 32, and 64 channels,
a 128-channel bottleneck, and three decoder stages with skip connections.
Each `DoubleConv` block contains two 3×3 convolutions with ReLU. Max pooling
reduces spatial dimensions; transposed convolutions upsample; a 1×1 convolution
produces the output logits.

### Syntax U-Net

- Checkpoint: `backend/results/unet_syntax_improved.pth`.
- Purpose in the current workflow: primary vessel-region mask and source for
  centerline/diameter geometry.
- Threshold: 0.50 after sigmoid.
- Architecture: U-Net encoder/decoder with concatenated skip features and no
  attention gates.

### Attention U-Net V4

- Checkpoint: `backend/results/attention_unet_stenosis_v4.pth`.
- Purpose: stenosis-region segmentation and experimental candidate extraction.
- Threshold: 0.20 after sigmoid.
- Architecture: the same three-level U-Net shape, with attention gates on the
  encoder skip features before decoder concatenation. Gates combine decoder
  gating features and encoder skip features through 1×1 convolutions,
  normalization, ReLU, and sigmoid weighting.

The local service uses CPU. Checkpoints are loaded with `weights_only=True`
and strict state-dictionary matching. A missing or incompatible checkpoint
causes an explicit failure.

## 3. Input and output processing

1. Upload validation decodes PNG/JPEG and records dimensions/size.
2. OpenCV reads the stored image in grayscale.
3. `uint8` pixels are converted to `float32` and divided by 255, yielding
   values in `[0,1]`; batch and channel dimensions are added.
4. No contrast enhancement, denoising, or pre-inference resize/padding is
   applied by this inference path.
5. The model emits logits; sigmoid produces a float probability map.
6. The map is thresholded at the model-specific cutoff to create a binary
   0/255 mask. If model output dimensions differ, the probability map is
   resized to original dimensions after inference.
7. A scaled 8-bit PNG visualization of the probability map, binary mask, and
   colored overlay are saved per analysis.

The U-Net skip paths require compatible input dimensions. Since the current
preprocessing does not pad to a multiple of the three pooling stages, unusual
dimensions can pass upload validation but fail during inference. The upload
limits are not a guarantee of inference memory/runtime.

The persisted probability PNG is a visualization, not a raw float-array
artifact. Candidate summaries use the in-memory probability values, but those
values are not calibrated probabilities of disease.

## 4. Combined workflow and persisted artifacts

`model_type=syntax` runs Syntax U-Net. `model_type=stenosis` runs Attention
U-Net V4 and attempts Syntax inference as a geometry-support step; if the
Syntax checkpoint is missing, the stenosis segmentation can still complete
with geometry explicitly unavailable. `model_type=combined` requires both
models and stores both outputs in one analysis record.

Each analysis ID gets a separate artifact directory. The result summary
stores presentation fields and data-root-relative paths. Normalized rows are
stored in segmentation, geometry, and stenosis tables. New runs do not
overwrite prior analysis directories. Separate analysis/persistence behavior
was verified in prior local testing, but a dedicated stress test of many
repeated identical runs is not recorded.

## 5. Postprocessing and candidates

`postprocess_mask` applies a 3×3 elliptical morphological closing and removes
8-connected components smaller than 20 pixels. The Syntax cleaned mask is
used for vessel geometry. Attention candidate extraction operates on the
thresholded Attention mask and uses 8-connected components with minimum area
10 pixels. Candidate output includes bounding box, centroid, area, mean
probability, and maximum probability.

The localization service draws colored candidate boxes and labels over the
original scan. Labels use the mean model output as a display value; it is not
a calibrated clinical confidence.

## 6. Centerline, geometry, and narrowing estimate

1. `skimage.morphology.skeletonize` reduces the cleaned binary Syntax mask to
   a one-pixel skeleton.
2. OpenCV's Euclidean distance transform estimates the distance from vessel
   pixels to background. Twice the skeleton-point distance is used as a
   local pixel diameter.
3. A NetworkX graph is built from skeleton pixels. Adjacent diagonal edges
   are suppressed where an orthogonal connection exists; paths between
   endpoint/junction regions are represented as branches.
4. Diameter profiles are stored in pixels. No pixel spacing or physical
   calibration is read from the image.
5. For branches with enough samples, the diameter profile is median-filtered
   (window size 5). Ten-sample median reference windows on each side of a
   candidate point are averaged. Estimated narrowing is
   `max(0, (1 - minimum_diameter / reference_diameter) * 100)`.
6. Reference asymmetry is labelled relatively consistent (≤15%), needs
   review (>15% to 30%), or poor (>30%). These labels do not establish an
   anatomical reference segment.

Branches with fewer than 25 diameter samples are skipped by the narrowing
estimator. Empty masks return empty geometry rather than fabricated values.
All output remains experimental and pixel-based.

## 7. Provisional severity classification

The implementation classifies estimated narrowing with provisional bands:

| Label | Implemented interval |
|---|---:|
| Normal | 0% to <25% |
| Mild | 25% to <50% |
| Moderate | 50% to <70% |
| Severe | 70% to <90% |
| Critical | 90% to 100% |

These are engineering thresholds in `severity_classification.py`, not
clinically validated criteria. The code marks results as not clinically
validated and includes a non-diagnostic notice.

## 8. Grad-CAM

`backend/app/services/explainability.py` computes experimental Grad-CAM for
Attention U-Net V4. It targets decoder block `dec2`; its scalar objective is
the mean of the top 1% predicted probability pixels. Feature activations and
gradients are combined, ReLU-filtered, upsampled to input dimensions,
normalized for display, color-mapped, and overlaid on the original grayscale
image. It is a visualization of model activation, not proof of correct
localization or clinical explanation.

## 9. Training code and dataset evidence

The repository contains training/evaluation scripts and the local workspace
contains an ARCADE-labelled dataset directory. The archive is not packaged in
Git. Its internal archive listing did not include a README or license file;
the dataset's source/license must be verified before redistribution.

Annotation JSON inventory in the local workspace:

| Task split | Train images / annotations | Validation images / annotations | Test images / annotations |
|---|---:|---:|---:|
| `syntax` | 1,000 / 4,976 | 200 / 1,168 | 300 / 1,672 |
| `stenosis` | 1,000 / 1,625 | 200 / 406 | 300 / 386 |

These are counts in the annotation JSON files, not a verified count of
image-mask pairs actually consumed by each training script.

`train_unet.py` defines Syntax U-Net training on generated ARCADE syntax
masks, with CPU, batch size 2, five epochs, Adam at 0.0003, seed 42, and a
weighted BCE-plus-Dice loss. It does not implement a validation loop in that
script. Running it writes to the runtime Syntax checkpoint path and can
overwrite that file; do not run it during a documentation/validation pass.

`train_attention_unet_v3.py` is a prior Attention U-Net training script with
validation and BCE plus focal-Tversky loss. It is not the V4 checkpoint
training script. `train_stenosis.py` defines a plain U-Net and writes a
different `unet_stenosis_v4.pth` name; it must not be confused with the
runtime Attention U-Net V4 checkpoint.

The local `attention_unet_v4_training.json` records: Original Attention U-Net,
35 requested/completed epochs, batch size 2, initial learning rate 0.0003,
positive weight 10, BCE + Focal Tversky, threshold 0.20, seed 42, rotation
range −8° to +8°, scale 0.95–1.05, translation fraction 0.03, intensity
augmentation, Gaussian noise, and best validation Dice
`0.3074962773483829`. The matching V4 training source and checkpoint hash
were not found, so this metadata does not make training fully reproducible.

## 10. Available evaluation results

The following are values recorded by local evaluation artifacts. They are
not clinical performance claims. The release includes the two runtime
checkpoints and the small V4 training-metadata JSON; per-image predictions
and evaluation output files under `backend/results/` remain excluded.

| Model/evaluation | Split and method | Recorded values |
|---|---|---|
| Attention U-Net V1 | 200 validation images; threshold sweep; best threshold 0.50 | Dice 0.2162007, IoU 0.1271155, precision 0.1394146, recall 0.7246698 |
| Attention U-Net V3 | 200 validation images; threshold sweep; best threshold 0.20 | Dice 0.2889434, IoU 0.1795803, precision 0.2246249, recall 0.5464458 |
| Attention U-Net V4 training metadata | Training-time best validation record; not an independent test | Best validation Dice 0.3074963 |
| Attention U-Net V4 candidate evaluation | 300 test images, 386 annotations; 8-connected candidates, area ≥10, greedy one-to-one box matching at IoU ≥0.50 | 2,667 candidates; TP 21, FP 2,646, FN 365; precision 0.0079, recall 0.0544, F1 0.0138; mean IoU 0.6105 among matched boxes |

The low V4 candidate precision/recall/F1 is a material limitation. The
candidate mean IoU applies only to matched boxes and must not be read as
overall segmentation quality. A separate 200-image validation summary records
macro Dice 0.2889434 and global-pixel Dice 0.2969651, but that artifact does
not identify a checkpoint/version or checkpoint hash; it is therefore not
attributed to the current V4 weights. The V1/V3 reports are historical and
not metrics for the current runtime V4 checkpoint.

No verified Syntax U-Net benchmark metric or clinical validation result was
found. Foreground-pixel counts from individual inference smoke tests are
outputs for those scans, not accuracy metrics.

## 11. Reproducibility and limitations

- Runtime inference can be smoke-tested with an existing scan and the included
  checkpoints; do not run training scripts as part of smoke testing.
- The dataset and generated masks are not in Git; verify dataset license and
  recreate required masks before attempting training.
- Model outputs are CPU-only and synchronous in the API.
- Input size compatibility, memory, and inference time depend on the scan.
- No clinical evaluation, external validation, calibration, physical scale,
  DICOM, or 3D workflow is established.
- Evaluation artifacts do not record a checkpoint hash; do not treat their
  presence alone as proof that the current checkpoint produced them.
