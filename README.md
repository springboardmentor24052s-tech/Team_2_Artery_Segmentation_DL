# Artery Segmentation and Stenosis Detection

ArteryAI is a local research prototype for managing coronary angiography cases,
running existing artery/stenosis segmentation checkpoints, and reviewing saved
image-derived results. It is **not a medical device**, is not clinically
validated, and must not be used to diagnose or direct treatment.

## Problem and objectives

Coronary angiography scans can be difficult to review consistently. This
project provides an existing React interface and FastAPI service to organize
case records, run segmentation models on supported 2D images, visualize model
outputs, calculate experimental pixel-based vessel geometry, and retain
analysis results for later review.

The objectives are to:

- Keep case, scan, and analysis records linked to a local user account.
- Run the existing Syntax U-Net, Attention U-Net V4, or combined workflow.
- Persist masks, probability-map images, overlays, geometry, candidates, and
  reports by analysis ID.
- Make stored results available in Case History, Case Details, dashboard
  summaries, and report exports.

## Features and current status

**Implemented locally:** registration/login/token refresh/logout, protected
case CRUD, PNG/JPEG upload, SQLite persistence, Syntax U-Net and Attention
U-Net V4 inference, combined analysis, protected result artifacts, dashboard
statistics, case history/details, JSON/CSV export controls, and selected
analysis PDF generation.

**Experimental:** stenosis candidates/localization, centerline and branch
geometry, pixel-based diameter/narrowing estimates, provisional severity
labels, and Grad-CAM. These are engineering outputs, not calibrated clinical
measurements.

**Not implemented or not verified:** DICOM/3D processing, clinical validation,
clinical accuracy claims, a production deployment configuration, and a
complete manual browser test of every workflow. Screens that compile are not
thereby considered manually tested.

## Technology

- Frontend: React 19, Vite 8, React Router, Axios, Tailwind CSS, Lucide.
- Backend: Python, FastAPI, Pydantic, SQLAlchemy, SQLite.
- ML/image processing: PyTorch, OpenCV, NumPy, SciPy, scikit-image, NetworkX.
- Reports: ReportLab.

## Screenshots

No reviewed application screenshots are currently committed. Capture real
screens from a locally running application before adding them here; do not use
mock result imagery as evidence of inference.

## Architecture

```mermaid
flowchart LR
  Browser[React frontend] -->|Bearer-authenticated REST| API[FastAPI local API]
  API --> Auth[Authentication and ownership checks]
  API --> Services[Upload, inference, geometry, report services]
  Auth --> DB[(SQLite)]
  Services --> DB
  Services --> Files[(Local uploads and analysis artifacts)]
  Services --> Models[Syntax U-Net and Attention U-Net V4 checkpoints]
```

The application binds to loopback by default. The diagram shows the main
frontend, API, database, storage, and model boundaries.

## Windows installation and startup

Prerequisites: Windows 10/11, Python 3.10+, and Node.js 20.19+ or 22.12+
(Vite 8 requirement). The project-root virtual environment and the two runtime
checkpoints are used by the local launcher.

From the repository root:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
Push-Location frontend
npm ci
Pop-Location
```

Open two PowerShell terminals at the repository root.

**Terminal 1 — backend**

```powershell
.\backend\start_local.ps1
```

**Terminal 2 — frontend**

```powershell
Push-Location frontend
npm run dev -- --host 127.0.0.1
```

Open the URL Vite prints (normally `http://127.0.0.1:5173`). The API is at
`http://127.0.0.1:8000`; interactive API documentation is at
`http://127.0.0.1:8000/docs`. Stop each foreground process with **Ctrl+C**.

The backend launcher creates `backend\.env` with a local random signing key
when needed and initializes the SQLite schema without resetting records. Do
not copy the signing key into frontend variables.

## Supported scans and data

- Decoded PNG/JPEG only; maximum upload size is 25 MiB, maximum dimension
  8192 pixels, and maximum 40 million pixels.
- DICOM and TIFF are not accepted by the current upload API.
- Default SQLite path: `backend\data\artery_segmentation.db`.
- Uploads and persisted artifacts: `backend\data\uploads` and
  `backend\data\results`.
- The existing checkpoints are
  `backend\results\unet_syntax_improved.pth` and
  `backend\results\attention_unet_stenosis_v4.pth`.
- The local ARCADE dataset is not included in this repository. Verify its
  provenance and license before copying or redistributing it.

Back up the database, uploads, and result files together before making
infrastructure or schema changes.

## API overview

The local FastAPI service exposes versioned endpoints under `/api/v1` for
authentication, users, cases, dashboard data, image uploads, and analyses.
Check `http://127.0.0.1:8000/health` for service health and
`http://127.0.0.1:8000/docs` for the interactive local API contract.

## Checks

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest tests -q
Pop-Location
.\.venv\Scripts\python.exe -m compileall backend\app backend\tests
Push-Location frontend
npm run lint
npm run build
Pop-Location
```

Most recently recorded checks: backend tests passed (12 tests), Python
compilation passed, and the frontend production build passed. Frontend lint
completed with 19 warnings and no errors. A full manual browser workflow for
every screen and export has not been verified.

## Important limitations

- Inference runs synchronously on CPU; inference availability depends on the
  required checkpoint being present and loadable.
- Model output maps are not calibrated confidence estimates.
- Vessel geometry and stenosis percentages are pixel-based; no physical scale
  calibration is recorded.
- Provisional severity thresholds are not clinical criteria.
- A prior deployed cloud case API returned HTTP 503; local operation is
  separate and does not repair or deploy that service.
- The codebase is a local research/demo prototype, not hardened for public
  internet exposure or clinical use.
