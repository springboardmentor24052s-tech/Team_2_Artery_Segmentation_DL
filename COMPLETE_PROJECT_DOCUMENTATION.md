# Complete Artery Segmentation Project Documentation

Consolidated reading copy of the repository documentation. This file brings the project overview, architecture, API, ML, database, deployment, validation, completion, audit, setup, PDF-report, and viva materials together. Original focused guides remain unchanged in the repository.

## Contents

- [README.md](#doc-readme-md)
- [PROJECT_DOCUMENTATION.md](#doc-project-documentation-md)
- [SYSTEM_ARCHITECTURE.md](#doc-system-architecture-md)
- [API_DOCUMENTATION.md](#doc-api-documentation-md)
- [MACHINE_LEARNING_DOCUMENTATION.md](#doc-machine-learning-documentation-md)
- [DATABASE_DOCUMENTATION.md](#doc-database-documentation-md)
- [DEPLOYMENT_GUIDE.md](#doc-deployment-guide-md)
- [TESTING_AND_VALIDATION.md](#doc-testing-and-validation-md)
- [PROJECT_COMPLETION_REPORT.md](#doc-project-completion-report-md)
- [VIVA_PREPARATION.md](#doc-viva-preparation-md)
- [PROJECT_AUDIT.md](#doc-project-audit-md)
- [LOCAL_SETUP.md](#doc-local-setup-md)
- [DATABASE_GUIDE.md](#doc-database-guide-md)
- [PDF_REPORT_GUIDE.md](#doc-pdf-report-guide-md)
- [frontend/README.md](#doc-frontend-readme-md)

---

<a id="doc-readme-md"></a>

## README.md

## Artery Segmentation and Stenosis Detection

ArteryAI is a local research prototype for managing coronary angiography cases,
running existing artery/stenosis segmentation checkpoints, and reviewing saved
image-derived results. It is **not a medical device**, is not clinically
validated, and must not be used to diagnose or direct treatment.

### Problem and objectives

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

### Features and current status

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

### Technology

- Frontend: React 19, Vite 8, React Router, Axios, Tailwind CSS, Lucide.
- Backend: Python, FastAPI, Pydantic, SQLAlchemy, SQLite.
- ML/image processing: PyTorch, OpenCV, NumPy, SciPy, scikit-image, NetworkX.
- Reports: ReportLab.

### Screenshots

No reviewed application screenshots are currently committed. Capture real
screens from a locally running application before adding them here; do not use
mock result imagery as evidence of inference.

### Architecture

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

The application binds to loopback by default. See
[SYSTEM_ARCHITECTURE.md](#doc-system-architecture-md) for request lifecycles,
database relationships, and Mermaid diagrams.

### Windows installation and startup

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
not copy the signing key into frontend variables. Full setup, optional LAN
considerations, and troubleshooting are in
[DEPLOYMENT_GUIDE.md](#doc-deployment-guide-md).

### Supported scans and data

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

Back up the database, uploads, and result files together. See
[DATABASE_DOCUMENTATION.md](#doc-database-documentation-md) for a safe procedure.

### API and implementation documentation

| Document                                                                    | Contents                                                          |
| --------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| [PROJECT_DOCUMENTATION.md](#doc-project-documentation-md)                   | Application components and end-to-end workflows                   |
| [SYSTEM_ARCHITECTURE.md](#doc-system-architecture-md)                       | Service boundaries, data flow, and database diagrams              |
| [API_DOCUMENTATION.md](#doc-api-documentation-md)                           | Active local endpoints and request/response contracts             |
| [MACHINE_LEARNING_DOCUMENTATION.md](#doc-machine-learning-documentation-md) | Models, preprocessing, geometry, evaluation evidence, limitations |
| [DATABASE_DOCUMENTATION.md](#doc-database-documentation-md)                 | Tables, relationships, initialization, backup/restore             |
| [DEPLOYMENT_GUIDE.md](#doc-deployment-guide-md)                             | Windows setup, startup, LAN cautions, and troubleshooting         |
| [TESTING_AND_VALIDATION.md](#doc-testing-and-validation-md)                 | Commands and verified/unverified test evidence                    |
| [PROJECT_COMPLETION_REPORT.md](#doc-project-completion-report-md)           | Completion status and known blockers                              |
| [VIVA_PREPARATION.md](#doc-viva-preparation-md)                             | Project explanation and viva questions                            |

Existing focused guides: [LOCAL_SETUP.md](#doc-local-setup-md),
[DATABASE_GUIDE.md](#doc-database-guide-md), and
[PDF_REPORT_GUIDE.md](#doc-pdf-report-guide-md).

### Checks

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

The full current verification record, including lint warnings and the local
API health check, is in [TESTING_AND_VALIDATION.md](#doc-testing-and-validation-md).

### Important limitations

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

---

<a id="doc-project-documentation-md"></a>

## PROJECT_DOCUMENTATION.md

## Project Documentation

### 1. Purpose and scope

ArteryAI is a local research/demo application for managing coronary
angiography case records, running two existing segmentation checkpoints, and
reviewing saved image-derived outputs. It provides engineering tools for
visualization and experimental measurements. It is not a medical device,
diagnostic tool, or clinically validated system.

The project preserves an existing React interface and FastAPI backend. The
local application stores accounts, cases, scan metadata, analysis records, and
artifact paths in SQLite and stores image files separately under a configured
data directory.

### 2. Implemented status

| Area                                                             | Status                                                                                                                        |
| ---------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Local authentication, refresh, logout, and profile               | Implemented; automated backend tests cover core token and password behavior                                                   |
| Case CRUD, user ownership, and dashboard summaries               | Implemented and tested with temporary databases                                                                               |
| PNG/JPEG upload and metadata persistence                         | Implemented; upload limits and decode validation are enforced                                                                 |
| Syntax U-Net / Attention U-Net V4 / combined inference           | Implemented; real local inference was previously verified with existing checkpoints                                           |
| Segmentation masks, probability-map images, overlays, candidates | Implemented and saved per analysis                                                                                            |
| Centerline, branch diameters, narrowing estimates                | Implemented as experimental pixel-based processing                                                                            |
| Grad-CAM                                                         | Implemented as an experimental Attention U-Net visualization                                                                  |
| Selected-analysis PDF and JSON/CSV export controls               | Implemented; PDF API has been exercised; complete export-file review is not independently repeated in this documentation pass |
| DICOM/3D processing and clinical validation                      | Not implemented                                                                                                               |
| Public-internet production deployment                            | Not configured or verified                                                                                                    |

The detailed test evidence and metric provenance are in
[TESTING_AND_VALIDATION.md](#doc-testing-and-validation-md) and
[MACHINE_LEARNING_DOCUMENTATION.md](#doc-machine-learning-documentation-md).

### 3. Frontend architecture

The Vite application entry point is `frontend/src/main.jsx`; route definitions
and protected layouts are in `frontend/src/App.jsx`. Shared contexts maintain
authentication, case data, and the theme preference. The services in
`frontend/src/services/` call the local API using the configured
`VITE_API_BASE_URL`; protected artifact requests attach the bearer token.

Existing pages provide registration/login, dashboard, Case History, case
creation, Case Details, scan upload/model selection, and a preprocessing
screen. Components and page layout are retained; this documentation does not
describe a replacement UI.

The frontend stores access and refresh tokens in browser localStorage and
refreshes them through the backend contract. This is a convenience for the
local application and has the usual XSS exposure of browser-accessible tokens.
The project does not use HttpOnly authentication cookies.

`frontend/src/mocks/mockCases.js` and a mock-mode environment flag exist, but
the current account/case/analysis service flow does not consume that module.
Keep real workflows connected to the API; do not treat demo data as inference.

### 4. Backend architecture

`backend/app/main.py` creates the FastAPI application, CORS middleware, startup
and shutdown lifecycle, and registers the active routers:

- `auth`, `users`, `cases`, `dashboard`, `images`, and `analyses`, mounted
  under `/api/v1`.
- Root and health/readiness endpoints.

At startup the application checks that the signing secret is at least 32
characters, creates configured storage folders, initializes schema version 1
without dropping data, and verifies the database on the readiness endpoint.
Model loading is lazy and occurs when inference is requested. Database
readiness does not prove that a checkpoint is available.

Some older route modules remain in the repository but are not registered by
`main.py`. They are not part of the active API contract. See
[API_DOCUMENTATION.md](#doc-api-documentation-md).

### 5. Authentication workflow

1. Registration accepts `name`, `email`, and `password`; email is normalized
   and password length is 8–128 characters.
2. The password is stored as a salted PBKDF2-HMAC-SHA256 hash; it is not
   returned by profile endpoints.
3. Login issues a short-lived access token and a refresh token. The response
   fields are `access_token`, `refresh_token`, `expires_in`, and `token_type`.
4. Refresh-token values are stored as hashes and are rotated during refresh.
5. Protected requests use `Authorization: Bearer <access_token>`.
6. Logout revokes refresh tokens for the authenticated account and increments
   its token version.
7. `GET /api/v1/users/me` returns the authenticated user profile.

The backend does not implement email verification, password reset, MFA, or
role-based accounts.

### 6. Case and scan workflow

1. An authenticated user creates a case. Case IDs are numeric database IDs;
   user IDs are strings.
2. The backend validates ownership before each case-scoped operation.
3. An image is uploaded as multipart form data. The backend checks the
   extension, decoded image format, file size, dimensions, and pixel count,
   then stores image bytes and an `uploaded_images` row.
4. The frontend submits an analysis request for a selected `image_id` and
   `model_type` (`syntax`, `stenosis`, or `combined`).
5. Inference is synchronous. The analysis row is created first, then marked
   completed or failed. A successful response includes the presentation data
   and links to artifacts.
6. Image and analysis results are stored under the authenticated user's
   directory and case/analysis IDs. Each analysis has its own output
   directory and database records.
7. Case Details retrieves saved analysis data and protected artifacts. PDF
   generation reads the selected analysis's persisted records and artifacts;
   it does not rerun inference.

Deleting a case is destructive: database child rows cascade and the case's
local upload/result folders are removed. A failure during file cleanup can
leave files after the database case has already been deleted.

### 7. Scan processing workflow

#### Input preparation

The stored image is decoded by OpenCV as grayscale. Pixel values are converted
to `float32` and divided by 255, then a batch and channel dimension are added.
The current path does not apply contrast enhancement, denoising, or
pre-inference resizing/padding. Images must fit the U-Net skip-connection
dimensions; dimensions not compatible with three pooling stages can fail
during inference even though they pass upload validation.

#### Model execution

- **Syntax U-Net:** one-channel vessel segmentation, threshold 0.50.
- **Attention U-Net V4:** one-channel stenosis-region segmentation/candidate
  map, threshold 0.20.
- **Combined:** runs both models on the same scan and stores both outputs.

The models run on CPU. A missing required checkpoint produces an explicit
service error; there is no success-shaped fake prediction.

#### Artifacts and measurements

For each selected model, the pipeline saves a binary mask, an 8-bit
probability-map visualization, and a colored overlay. It also saves grayscale
and normalized preprocessing views. These saved probability PNGs are scaled
visualizations; they are not raw floating-point probability files and their
values are not calibrated confidence estimates.

The Syntax mask is postprocessed with 3×3 elliptical closing and removal of
connected components smaller than 20 pixels. It supplies the vessel
centerline/geometry source. Centerlines are produced by skeletonization;
branch paths are traced in a pixel graph; local diameters use twice the
Euclidean distance-transform radius. The stenosis report compares a smoothed
local diameter with median reference windows on both sides.

Attention U-Net candidate regions are 8-connected components of its threshold
mask with a default minimum area of 10 pixels. Candidate boxes and overlays
are visual localization aids, not confirmed lesions. Geometry uses pixels;
there is no physical scale calibration.

### 8. Persistence, exports, and reports

The SQLite schema contains nine tables: schema version, users, refresh tokens,
cases, uploaded images, analyses, segmentation results, geometry results, and
stenosis results. Original scans and generated artifacts are files, not
database BLOBs. Each analysis stores a JSON presentation summary and
data-root-relative artifact map, plus normalized result rows.

Case History and Case Details retrieve backend records. JSON/CSV export
controls are present in Case Details; report output is derived from the
selected case/analysis data available to the frontend. A full browser-level
check of every exported file's contents is still pending.

The PDF endpoint checks ownership and analysis-to-case association, uses only
the selected saved analysis, and omits unavailable/unsafe artifacts instead
of inventing results. The PDF and UI state label geometry and severity as
experimental.

### 9. Error handling

The API uses HTTP errors for invalid credentials, missing/foreign records,
unsupported image formats, file/image limits, invalid model selection,
missing checkpoints, unavailable saved operations, and inference/report
failures. FastAPI request validation returns 422 responses. Analysis failures
are recorded where possible and are not returned as completed analyses.

The readiness endpoint checks SQLite connectivity only. It does not check the
model checkpoints or every artifact file. Missing image/artifact files are
reported on their retrieval routes.

### 10. Security and limitations

- By default the local launcher binds the API to `127.0.0.1`; CORS is
  configured for local frontend origins.
- Backend signing secrets belong only in the ignored backend `.env` file.
- Passwords and refresh tokens are not stored in plaintext.
- Case, image, analysis, PDF, and artifact reads are ownership-checked.
- SQLite and local scan files are not encrypted by the application; protect
  the operating-system account, disk, and backups.
- Browser localStorage is accessible to same-origin JavaScript.
- The app is not hardened for public internet exposure. There is no rate
  limiting, MFA, production secrets manager, or clinical audit process.
- Pixel measurements, candidate scores, severity labels, and Grad-CAM are
  experimental and are not clinically validated.
- DICOM, TIFF, 3D volumes, physical units, clinical accuracy claims, and
  clinical decision support are outside the current implementation.
- Training provenance for the V4 checkpoint is incomplete: a metadata JSON
  exists, but a matching V4 training script/checkpoint fingerprint was not
  found.

See the focused architecture, API, ML, and database documents for details.

---

<a id="doc-system-architecture-md"></a>

## SYSTEM_ARCHITECTURE.md

## System Architecture

### 1. System boundary

The default deployment is one Windows workstation running a React/Vite browser
client and a FastAPI API on loopback. SQLite holds structured records; uploaded
scans and generated results are stored as files. PyTorch loads the two local
checkpoints for synchronous CPU inference.

```mermaid
flowchart LR
  subgraph Workstation[Windows workstation]
    Browser[React + Vite browser]
    API[FastAPI application]
    Services[Authentication, case, upload, analysis, geometry, PDF services]
    DB[(SQLite database)]
    Store[(Local uploads and result artifacts)]
    Syntax[Syntax U-Net checkpoint]
    Attention[Attention U-Net V4 checkpoint]
    Browser -->|HTTP REST / bearer token| API
    API --> Services
    Services --> DB
    Services --> Store
    Services --> Syntax
    Services --> Attention
  end
```

The deployed Render service is not on the required local request path. A prior
cloud case API returned HTTP 503; no cloud configuration is changed by this
local application.

### 2. Frontend/backend interaction

```mermaid
sequenceDiagram
  actor User
  participant UI as React UI
  participant API as FastAPI /api/v1
  participant Auth as Token and ownership dependencies
  participant DB as SQLite
  participant Files as Local data directory
  participant ML as PyTorch/OpenCV services

  User->>UI: Sign in or register
  UI->>API: POST /auth/login or /auth/register
  API->>DB: Verify/store account and token hashes
  API-->>UI: Token or profile response
  UI->>API: Authenticated case/image request
  API->>Auth: Validate bearer token and ownership
  Auth->>DB: Resolve account/case
  UI->>API: POST analysis?image_id=...&model_type=...
  API->>DB: Create processing analysis record
  API->>ML: Decode grayscale image and run selected model(s)
  ML->>Files: Save per-analysis masks, overlays, geometry artifacts
  API->>DB: Save result rows and presentation/artifact map
  API-->>UI: Persisted analysis response
  UI->>API: GET saved analysis/artifact/PDF
  API->>Auth: Re-check ownership
  API->>DB: Resolve selected analysis
  API->>Files: Read only referenced data-root paths
  API-->>UI: Saved response, image bytes, or PDF bytes
```

Analysis execution is synchronous in the request. The API records a processing
row before inference and marks it completed or failed. It does not use a task
queue or background worker.

### 3. Active backend modules

`backend/app/main.py` registers these routers under `/api/v1`:

| Router      | Responsibility                                                                     |
| ----------- | ---------------------------------------------------------------------------------- |
| `auth`      | Registration, login, refresh rotation, logout                                      |
| `users`     | Current authenticated profile                                                      |
| `cases`     | User-owned case CRUD                                                               |
| `dashboard` | User-scoped persisted statistics                                                   |
| `images`    | Validated image upload and protected image retrieval                               |
| `analyses`  | Inference, analysis retrieval, artifacts, geometry result retrieval, Grad-CAM, PDF |

The active schema is available through FastAPI `/openapi.json` and Swagger UI
at `/docs`. Older route modules that are not included in `main.py` are not
runtime endpoints.

### 4. Database and artifact relationships

```mermaid
erDiagram
  USERS ||--o{ REFRESH_TOKENS : has
  USERS ||--o{ CASES : owns
  CASES ||--o{ UPLOADED_IMAGES : contains
  CASES ||--o{ ANALYSES : has
  UPLOADED_IMAGES ||--o{ ANALYSES : analyzed_as
  ANALYSES ||--o{ SEGMENTATION_RESULTS : persists
  ANALYSES ||--o{ GEOMETRY_RESULTS : persists
  ANALYSES ||--o{ STENOSIS_RESULTS : persists
  SCHEMA_VERSIONS {
    int id PK
    int version
    datetime applied_at
  }
  USERS {
    string id PK
    string email UK
    string hashed_password
    int token_version
  }
  REFRESH_TOKENS {
    int id PK
    string user_id FK
    string token_hash UK
    datetime expires_at
    boolean revoked
  }
  CASES {
    int id PK
    string user_id FK
    string case_name
    string status
  }
  UPLOADED_IMAGES {
    int id PK
    int case_id FK
    string storage_path
    int width
    int height
  }
  ANALYSES {
    int id PK
    int case_id FK
    int image_id FK
    string analysis_status
    json result_summary
  }
  SEGMENTATION_RESULTS {
    int id PK
    int analysis_id FK
    string mask_path
    string probability_map_path
  }
  GEOMETRY_RESULTS {
    int id PK
    int analysis_id FK
    json diameter_measurements
    string measurement_unit
  }
  STENOSIS_RESULTS {
    int id PK
    int analysis_id FK
    float stenosis_percentage
    string severity_classification
  }
```

Database rows contain metadata, status, measurements, and relative file paths.
Image bytes and output images live below `ARTERY_DATA_DIR` (default
`backend/data`):

- `uploads/<user-id>/<case-id>/<generated-file-name>`
- `results/<user-id>/<case-id>/<analysis-id>/<artifact-name>`

The `analyses.result_summary` JSON stores a presentation payload and artifact
map. Normalized segmentation, geometry, and stenosis tables support queries
and reporting. Database and file backups must be kept together.

### 5. Analysis pipeline

```mermaid
flowchart TD
  Upload[Validate PNG/JPEG] --> Save[Save bytes and image metadata]
  Save --> Select{model_type}
  Select -->|syntax| Syntax[Syntax U-Net]
  Select -->|stenosis| Attention[Attention U-Net V4]
  Select -->|combined| Both[Run both models]
  Syntax --> Outputs[Mask, probability visualization, overlay]
  Attention --> Outputs
  Both --> Outputs
  Syntax --> Vessel[Cleaned vessel mask]
  Vessel --> Geometry[Skeleton, branches, diameters, narrowing]
  Attention --> Candidates[Connected components and localization]
  Outputs --> Persist[Analysis row, result rows, files]
  Geometry --> Persist
  Candidates --> Persist
  Persist --> UI[Case Details / artifacts / JSON-CSV / PDF]
```

The Attention output is used for stenosis candidate regions. The Syntax mask
is used for vessel geometry when available. This provenance is reflected in
the saved presentation. Geometry and narrowing measurements are pixel-based
and experimental.

### 6. Lifecycle and deployment

At startup `start_local.ps1` loads backend settings, creates a local random
JWT key if necessary, sets the default data directory and CORS origins, and
launches Uvicorn at `127.0.0.1:8000`. FastAPI checks the signing key, creates
the directories, initializes version-1 SQLite tables non-destructively, and
disposes the engine on shutdown. Vite serves the frontend on port 5173.

`GET /health` checks that the API process responds.
`GET /api/v1/health/ready` checks SQLite connectivity; neither endpoint
validates checkpoint availability. Missing model files are reported when the
corresponding inference is requested.

LAN use requires explicitly binding the backend and frontend to a private
interface, setting the exact CORS origins, and restricting firewall access.
The repository does not provide TLS termination or a hardened public
deployment. Do not expose it directly to the internet.

```mermaid
flowchart LR
  subgraph Local[Default local workstation]
    UI[Browser at 127.0.0.1:5173] --> API[FastAPI at 127.0.0.1:8000]
    API --> DB[(SQLite and local files)]
  end
  Cloud[Render/cloud service] -. not required for local workflow .- API
  LAN[Optional trusted LAN demonstration] -. explicit bind, CORS, firewall .- API
```

The dotted cloud link is intentionally not an active dependency. The optional
LAN path is a development/demo configuration and is not a public deployment
architecture.

---

<a id="doc-api-documentation-md"></a>

## API_DOCUMENTATION.md

## Local API Documentation

### Base URL and authentication

The local API base is `http://127.0.0.1:8000/api/v1`. Interactive docs are at
`http://127.0.0.1:8000/docs`; the generated contract is at
`http://127.0.0.1:8000/openapi.json`.

Unless noted otherwise, protected routes require:

```http
Authorization: Bearer <access_token>
```

Registration, login, token refresh, root health, API health, and readiness
checks do not require a bearer token. Registration returns a user profile;
the client must then log in to receive tokens.

This document describes routes registered by `backend/app/main.py`, not older
unmounted route modules or the separate deployed Render API.

### Common types and errors

- User IDs are strings; case, image, and analysis IDs are numeric integers.
- Standard request validation errors are HTTP 422 with a `detail` list.
- Common application errors include 400 (invalid/empty image), 401
  (credentials/token), 404 (missing or non-owned record/artifact), 409
  (duplicate email or unavailable saved operation), 413 (upload limits), 415
  (unsupported image), 500 (database/report/inference failure), and 503
  (missing required model checkpoint or database readiness failure).
- Case ownership failures are reported as not found rather than exposing
  another user's records.

### Health

| Method and path            | Auth | Behavior and response                                                                                |
| -------------------------- | ---- | ---------------------------------------------------------------------------------------------------- |
| `GET /`                    | No   | `{"message":"ArteryAI local backend is running","status":"ok"}`                                      |
| `GET /health`              | No   | `{"status":"healthy"}`; checks API process only                                                      |
| `GET /api/v1/health/ready` | No   | `{"status":"ready","database":"connected"}` after `SELECT 1`; returns 503 when SQLite is unavailable |

Readiness does not verify model checkpoints or all stored artifact files.

### Authentication and profile

#### `POST /api/v1/auth/register`

Body:

```json
{
  "name": "<display name>",
  "email": "user@example.test",
  "password": "<8-128 characters>"
}
```

Email is trimmed/lowercased and validated. Name is trimmed and cannot be
blank. Success is HTTP 201 and returns:

```json
{
  "id": "<string>",
  "name": "<display name>",
  "email": "user@example.test",
  "is_active": true,
  "created_at": "<ISO-8601 datetime>"
}
```

Duplicate email returns 409. This route does not return tokens.

#### `POST /api/v1/auth/login`

Body:

```json
{ "email": "user@example.test", "password": "<password>" }
```

Success is HTTP 200:

```json
{
  "access_token": "<redacted>",
  "refresh_token": "<redacted>",
  "expires_in": 900,
  "token_type": "bearer"
}
```

`expires_in` is seconds; the default access lifetime is 15 minutes. Invalid
credentials return 401.

#### `POST /api/v1/auth/refresh`

Body: `{"refresh_token":"<redacted>"}`. Success returns a new
`access_token`, rotated `refresh_token`, `expires_in`, and `token_type`.
Invalid, expired, revoked, or reused refresh tokens return 401.

#### `POST /api/v1/auth/logout`

Requires a valid access token. Body is optional:
`{"refresh_token":"<redacted>"}`. It revokes the user's refresh tokens,
increments the access-token version, and returns
`{"message":"Logged out successfully."}`.

#### `GET /api/v1/users/me`

Requires access token. Returns the current profile fields:
`id`, `name`, `email`, `is_active`, and `created_at`.

### Cases

#### `GET /api/v1/sql/cases`

Returns an array of cases owned by the authenticated user, newest first. Each
case includes `case_id`, `user_id`, `case_name`, `imaging_modality`,
`target_vessel`, `status`, `description`, `notes`, `created_at`,
`updated_at`, and `latest_analysis`.

#### `POST /api/v1/sql/cases`

Body:

```json
{
  "case_name": "<required, 1-150 characters>",
  "imaging_modality": "<optional, max 50>",
  "target_vessel": "<optional, max 100>",
  "description": "<optional, max 2000>",
  "notes": "<optional, max 2000>",
  "status": "pending"
}
```

Success is HTTP 201 and returns the case representation with a numeric
`case_id`. Supported status labels include created/pending,
awaiting-upload, uploaded, processing, completed, and failed; the API
normalizes them to display values.

#### `GET /api/v1/sql/cases/{case_id}`

Returns the owned case; missing and non-owned cases return 404.

#### `PATCH /api/v1/sql/cases/{case_id}`

Accepts any non-empty subset of the case fields above. At least one supported
field is required. Empty case names and unsupported statuses return 422.
Returns the updated case.

#### `DELETE /api/v1/sql/cases/{case_id}`

Deletes the owned case and cascaded database rows, then removes associated
local upload/result folders. This is destructive and not reversible by the
API. Success returns `{"message":"Case deleted.","case_id":<integer>}`.
If filesystem cleanup fails after the database commit, the API reports an
error and files may remain.

#### `GET /api/v1/sql/cases/{case_id}/summary`

Returns the same serialized owned-case representation as the case detail
route.

### Images

#### `POST /api/v1/sql/cases/{case_id}/images`

Multipart form field: `file`. Accepted decoded formats are PNG/JPEG, with a
maximum 25 MiB, 8192 pixels per dimension, and 40 million pixels. The
extension must match the decoded content. Success is HTTP 201 and returns:
`image_id`, `case_id`, original/stored filenames, relative `storage_path`,
`file_format`, `width`, `height`, `file_size`, `uploaded_at`, and `image_url`.

Invalid/corrupt content returns 400, excessive size/dimensions 413, and
unsupported content 415.

#### `GET /api/v1/sql/cases/{case_id}/images`

Returns an array of image metadata for the owned case.

#### `GET /api/v1/sql/cases/{case_id}/images/{image_id}`

Returns the original stored PNG or JPEG as image bytes after checking case
ownership and image association. Missing metadata or file returns 404.

### Analyses

#### `POST /api/v1/sql/cases/{case_id}/analyses`

Query parameters:

- `image_id`: integer ID of an image already attached to this case.
- `model_type`: `syntax`, `stenosis`, or `combined`.

Example:

```http
POST /api/v1/sql/cases/42/analyses?image_id=7&model_type=combined
Authorization: Bearer <access_token>
```

There is no JSON request body. The API runs inference synchronously. Success
returns a presentation object containing `analysis_id`, `image_id`,
`analysis_status`, `caseId`, `caseStatus`, `modelType`, `file`,
`caseSegmentation`/`segmentation`, `preprocessing`, `geometryResults`,
artifact URLs, and an experimental-results notice. IDs in the response are
not all the same type: `caseId` in the presentation is a string while the
database and other API IDs are integers.

Missing model checkpoint returns 503. Inference errors return 500 and the
analysis is marked failed where the database remains available. Invalid model
selection returns 422.

#### `GET /api/v1/sql/cases/{case_id}/analyses`

Returns the owned case's saved analysis list, newest first. Entries include
analysis/image IDs, model name, status, start/completion times, error message,
and saved `result_summary`.

#### `GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}`

Returns the selected saved analysis, its associated image metadata, status,
and persisted result summary. Both the case and analysis relationship are
ownership-checked.

#### `GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/artifacts/{artifact_name}`

Returns a protected artifact file referenced by that analysis. Depending on
the extension, the media type is PNG, JSON, or generic binary. Common names
include `original`, preprocessing images, Syntax/Attention masks and overlays,
probability-map PNGs, cleaned masks, centerline overlays, localization image,
stenosis report, and optional Grad-CAM files. Only artifacts saved for that
analysis are available. Missing files/artifacts return 404.

#### `POST /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/geometry/{operation}?model_type=syntax`

Returns a previously persisted geometry object; this endpoint does not rerun
geometry calculations. `operation` is `postprocessing`, `centerline`, or
`stenosis-report`. `model_type` is `syntax` or `stenosis` (default `syntax`).
Unsupported operation returns 404; an operation not stored for this analysis
returns 409.

#### `POST /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/explainability/gradcam`

Requires multipart `file` (the scan to explain) and a completed saved
analysis. It generates an experimental Attention U-Net V4 Grad-CAM, stores
the heatmap/overlay under that analysis, updates its result summary, and
returns `success`, method, target layer, experimental flag, and artifact URLs.
An incomplete analysis returns 409; a missing checkpoint returns 503.

#### `GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf`

Returns `application/pdf` bytes with a download filename. The case and
analysis must belong together and be owned by the caller. Report contents use
the selected analysis's persisted results; inference is not rerun.

### Dashboard

#### `GET /api/v1/dashboard/summary`

Requires access token. The response is scoped to the current user and includes
counts for cases, scans, analyses, completion/failure states, segmentation,
geometry, extracted/evaluated branches, candidate totals, workflow
distribution, seven-day activity, up to five recent analyses, and checkpoint
availability. Candidate and geometry values come from saved analysis
summaries/result rows, not a global dataset benchmark.

### Unmounted route modules

`backend/app/main.py` does not register older route definitions in
`analysis.py`, `analysis_backup.py`, `geometry.py`, `explainability.py`, or
the empty `upload.py`. Do not treat their prefixes as supported API endpoints.

---

<a id="doc-machine-learning-documentation-md"></a>

## MACHINE_LEARNING_DOCUMENTATION.md

## Machine Learning and Image Processing

### 1. Scope and warning

The local ML pipeline segments 2D grayscale angiography images and derives
experimental image-space geometry. It has not been clinically validated. It
does not provide diagnosis, calibrated confidence, physical vessel
measurements, or treatment recommendations.

### 2. Runtime models

The inference implementation is in `backend/app/services/segmentation.py`.
Both models accept one grayscale channel and return one logit channel. The
model architectures have three encoder stages with 16, 32, and 64 channels,
a 128-channel bottleneck, and three decoder stages with skip connections.
Each `DoubleConv` block contains two 3×3 convolutions with ReLU. Max pooling
reduces spatial dimensions; transposed convolutions upsample; a 1×1 convolution
produces the output logits.

#### Syntax U-Net

- Checkpoint: `backend/results/unet_syntax_improved.pth`.
- Purpose in the current workflow: primary vessel-region mask and source for
  centerline/diameter geometry.
- Threshold: 0.50 after sigmoid.
- Architecture: U-Net encoder/decoder with concatenated skip features and no
  attention gates.

#### Attention U-Net V4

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

### 3. Input and output processing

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

### 4. Combined workflow and persisted artifacts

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

### 5. Postprocessing and candidates

`postprocess_mask` applies a 3×3 elliptical morphological closing and removes
8-connected components smaller than 20 pixels. The Syntax cleaned mask is
used for vessel geometry. Attention candidate extraction operates on the
thresholded Attention mask and uses 8-connected components with minimum area
10 pixels. Candidate output includes bounding box, centroid, area, mean
probability, and maximum probability.

The localization service draws colored candidate boxes and labels over the
original scan. Labels use the mean model output as a display value; it is not
a calibrated clinical confidence.

### 6. Centerline, geometry, and narrowing estimate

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

### 7. Provisional severity classification

The implementation classifies estimated narrowing with provisional bands:

| Label    | Implemented interval |
| -------- | -------------------: |
| Normal   |           0% to <25% |
| Mild     |          25% to <50% |
| Moderate |          50% to <70% |
| Severe   |          70% to <90% |
| Critical |          90% to 100% |

These are engineering thresholds in `severity_classification.py`, not
clinically validated criteria. The code marks results as not clinically
validated and includes a non-diagnostic notice.

### 8. Grad-CAM

`backend/app/services/explainability.py` computes experimental Grad-CAM for
Attention U-Net V4. It targets decoder block `dec2`; its scalar objective is
the mean of the top 1% predicted probability pixels. Feature activations and
gradients are combined, ReLU-filtered, upsampled to input dimensions,
normalized for display, color-mapped, and overlaid on the original grayscale
image. It is a visualization of model activation, not proof of correct
localization or clinical explanation.

### 9. Training code and dataset evidence

The repository contains training/evaluation scripts and the local workspace
contains an ARCADE-labelled dataset directory. The archive is not packaged in
Git. Its internal archive listing did not include a README or license file;
the dataset's source/license must be verified before redistribution.

Annotation JSON inventory in the local workspace:

| Task split | Train images / annotations | Validation images / annotations | Test images / annotations |
| ---------- | -------------------------: | ------------------------------: | ------------------------: |
| `syntax`   |              1,000 / 4,976 |                     200 / 1,168 |               300 / 1,672 |
| `stenosis` |              1,000 / 1,625 |                       200 / 406 |                 300 / 386 |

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

### 10. Available evaluation results

The following are values recorded by local evaluation artifacts. They are
not clinical performance claims. The release includes the two runtime
checkpoints and the small V4 training-metadata JSON; per-image predictions
and evaluation output files under `backend/results/` remain excluded.

| Model/evaluation                        | Split and method                                                                                                | Recorded values                                                                                                            |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Attention U-Net V1                      | 200 validation images; threshold sweep; best threshold 0.50                                                     | Dice 0.2162007, IoU 0.1271155, precision 0.1394146, recall 0.7246698                                                       |
| Attention U-Net V3                      | 200 validation images; threshold sweep; best threshold 0.20                                                     | Dice 0.2889434, IoU 0.1795803, precision 0.2246249, recall 0.5464458                                                       |
| Attention U-Net V4 training metadata    | Training-time best validation record; not an independent test                                                   | Best validation Dice 0.3074963                                                                                             |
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

### 11. Reproducibility and limitations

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

---

<a id="doc-database-documentation-md"></a>

## DATABASE_DOCUMENTATION.md

## Database Documentation

### Technology and locations

The local backend uses SQLAlchemy with SQLite. The default database is
`backend\data\artery_segmentation.db`. `ARTERY_DATA_DIR` changes the default
data root; a non-empty `DATABASE_URL` selects the SQLite database file.
Uploads and result artifacts remain under `ARTERY_DATA_DIR` in `uploads` and
`results`.

Avoid setting `DATABASE_URL` to a path inside a source directory. Keep the
database, uploads, and results together and excluded from Git. The application
does not encrypt SQLite or image files at rest.

### Tables and relationships

The current version-1 schema has nine tables:

| Table                  | Purpose and key relationship                                                                   |
| ---------------------- | ---------------------------------------------------------------------------------------------- |
| `schema_versions`      | Current schema version and application time                                                    |
| `users`                | Account profile, unique normalized email, password hash, active state, token version           |
| `refresh_tokens`       | Hashed refresh-token value, user FK, expiry and revocation state                               |
| `cases`                | User-owned case metadata; numeric integer primary key                                          |
| `uploaded_images`      | Case-owned image metadata; file bytes live on disk                                             |
| `analyses`             | Case/image relationship, model name, status, timestamps, error, JSON presentation/artifact map |
| `segmentation_results` | Per-analysis model mask/probability paths, dimensions, foreground count, metadata              |
| `geometry_results`     | Per-analysis centerline path, branch counts, pixel diameters, metadata                         |
| `stenosis_results`     | Per-analysis branch narrowing estimate, provisional label, validation flag, units              |

Relationships: a user owns many cases and refresh tokens; a case has images
and analyses; an analysis references one input image and can have segmentation,
geometry, and stenosis rows. Foreign keys and ORM relationships cascade child
records on deletion. `users.email` is uniquely indexed. Cases, images,
analyses, and result records have lookup indexes.

There is no separate patient table, model registry, or role table. The user
profile ID is a string; case/image/analysis IDs are integer values.

### Password and token storage

Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes with 600,000
iterations. Refresh tokens are stored as SHA-256 hashes. Access tokens are
signed with a backend-only HS256 secret. Never include a real `.env` file or
database in documentation, logs, or Git.

### Initialization and schema changes

FastAPI startup calls `initialize_database()`:

1. It refuses to modify a non-empty database without a `schema_versions`
   table.
2. It refuses to start when the recorded version is unsupported.
3. It uses SQLAlchemy `create_all` for missing tables and records version 1.
4. It does not drop tables, reset records, or perform automatic migrations.

No Alembic migration history was found. Any future schema change needs an
explicit, reviewed migration and backup/restore test; do not bypass the
startup guard by deleting the database.

For read-only inspection:

```powershell
.\.venv\Scripts\python.exe backend\inspect_database.py
```

The inspector refuses a missing database and avoids displaying password
hashes, refresh-token hashes, or token values.

### File persistence

File paths are data-root-relative and resolved with containment checks:

```text
backend\data\uploads\<user-id>\<case-id>\<generated-file-name>
backend\data\results\<user-id>\<case-id>\<analysis-id>\<artifact-name>
```

The original filename is stored as metadata; the saved filename is generated.
Result artifacts include masks, overlays, scaled probability-map images,
preprocessing visualizations, geometry outputs, candidate localization, and
optional Grad-CAM. The database stores paths and summary metadata rather than
the image bytes themselves.

### Safe backup

1. Stop the backend with Ctrl+C so SQLite has no active writer.
2. Copy the complete data directory to a dated, access-controlled backup
   location. For example:

   ```powershell
   $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
   $backup = Join-Path "D:\ArteryAI-Backups" $stamp
   New-Item -ItemType Directory -Path $backup -Force | Out-Null
   Copy-Item -Path "backend\data\*" -Destination $backup -Recurse
   ```

3. Confirm that the backup contains the database plus any `uploads` and
   `results` folders. Secure it as sensitive data.
4. Keep more than one protected backup if the records matter. A copied
   database without its referenced files is incomplete.

### Safe restore drill

Do not overwrite the working data directory to test a restore. Copy a backup
to a new empty directory, point `ARTERY_DATA_DIR` at that directory, keep
`DATABASE_URL` empty so the database is resolved inside it, and start the
application against the copy. Verify health/readiness and inspect records
read-only. Keep the original application directory untouched until the
restored copy has been checked.

```powershell
$restore = "D:\ArteryAI-Restore-Test"
New-Item -ItemType Directory -Path $restore -Force | Out-Null
Copy-Item -Path "D:\ArteryAI-Backups\<dated-backup>\*" -Destination $restore -Recurse
$env:ARTERY_DATA_DIR = $restore
$env:DATABASE_URL = ""
.\backend\start_local.ps1
```

Use an isolated PowerShell window for the restore test; do not copy this
example over an active directory. For an actual recovery, make a second backup
of the current data first and have the database administrator review the
destination.

### Deletion and retention

Deleting a case through the API cascades its database rows and removes its
upload/result directories. It is destructive. If filesystem cleanup fails
after the database commit, orphaned files can remain. No automatic retention
or archival policy is configured.

---

<a id="doc-deployment-guide-md"></a>

## DEPLOYMENT_GUIDE.md

## Windows Deployment and Local Run Guide

### Supported local setup

- Windows 10/11 and PowerShell.
- Python 3.10 or later.
- Node.js 20.19+ or 22.12+ and npm (Vite 8 requirement).
- Existing runtime files:
  - `backend\results\unet_syntax_improved.pth`
  - `backend\results\attention_unet_stenosis_v4.pth`

The Python requirements are not version-pinned. `requirements-dev.txt` adds
`pytest` and `httpx` to the backend requirements. The frontend uses
`package-lock.json`; `npm ci` installs the locked Node dependency tree.

### Install

From the repository root:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
Push-Location frontend
npm ci
Pop-Location
```

Do not install into or commit a shared environment. The project root
`.venv`, `frontend\node_modules`, and generated frontend build output are
ignored by Git.

### Environment configuration

`backend\.env.example` is a template. The standard launcher uses
`backend\.env`; it creates a random JWT secret there if no secret is configured
and preserves it across restarts. Do not display, copy, or commit the secret.

| Backend setting        | Purpose                                                                      |
| ---------------------- | ---------------------------------------------------------------------------- |
| `DATABASE_URL`         | Optional SQLite URL; leave empty to use the database below `ARTERY_DATA_DIR` |
| `ARTERY_DATA_DIR`      | Optional root for SQLite, uploads, and results; default `backend\data`       |
| `JWT_SECRET_KEY`       | Backend-only signing key; minimum 32 characters                              |
| `ACCESS_TOKEN_MINUTES` | Access-token expiry; default 15                                              |
| `REFRESH_TOKEN_DAYS`   | Refresh-token expiry; default 30                                             |
| `MAX_UPLOAD_BYTES`     | Upload byte limit; default 26,214,400 (25 MiB)                               |
| `FRONTEND_ORIGINS`     | Comma-separated allowed browser origins                                      |

`frontend\.env.example` documents:

- `VITE_API_BASE_URL`, normally `http://127.0.0.1:8000/api/v1`.
- `VITE_BACKEND_URL`, normally `http://127.0.0.1:8000`.
- Supported image extensions and the upload-size UI setting.

Copy it to `frontend\.env.local` only for machine-specific overrides. Never
put JWT or database credentials in any `VITE_*` setting; Vite variables are
bundled into browser-visible code. Restart Vite after changing its environment.

### Start services

Open two PowerShell terminals at the repository root.

**Backend terminal**

```powershell
.\backend\start_local.ps1
```

The script loads `backend\.env`, defaults to the root `.venv` interpreter,
initializes local folders/database safely, and runs Uvicorn at
`http://127.0.0.1:8000`.

**Frontend terminal**

```powershell
Push-Location frontend
npm run dev -- --host 127.0.0.1
```

Open the printed Vite URL, normally `http://127.0.0.1:5173`. Check
`http://127.0.0.1:8000/health`,
`http://127.0.0.1:8000/api/v1/health/ready`, and
`http://127.0.0.1:8000/docs`.

The root `README.md` and `LOCAL_SETUP.md` provide the shortest startup path.

### Shutdown

Press Ctrl+C in the frontend terminal, wait for the PowerShell prompt, then
press Ctrl+C in the backend terminal and wait for its prompt. Do not kill
processes by name; the application runs in the foreground. The backend
launcher does not create a service or PID file.

### Database and storage

Default locations:

```text
backend\data\artery_segmentation.db
backend\data\uploads\
backend\data\results\
```

Startup creates missing tables but does not reset records. Unsupported or
unversioned non-empty schemas stop startup. Back up the database and both
artifact folders together. See [DATABASE_DOCUMENTATION.md](#doc-database-documentation-md).

### Optional LAN access

The normal launcher binds only to loopback. LAN access is an opt-in
development configuration, not a secure internet deployment:

1. Use a private, trusted network and a dedicated test data directory.
2. Add the exact frontend origin (for example
   `http://<workstation-lan-ip>:5173`) to `FRONTEND_ORIGINS`.
3. Set `VITE_API_BASE_URL` to
   `http://<workstation-lan-ip>:8000/api/v1` and
   `VITE_BACKEND_URL` to `http://<workstation-lan-ip>:8000`.
4. Start Vite with `npm run dev -- --host 0.0.0.0`.
5. To bind Uvicorn to the LAN interface, run from `backend` after configuring
   the environment:

   ```powershell
   ..\.venv\Scripts\python.exe -m uvicorn app.main:app --env-file .env --host 0.0.0.0 --port 8000
   ```

6. Restrict Windows Firewall rules to the private subnet and close them after
   the demonstration.

The codebase does not supply TLS termination, rate limiting, a production
secrets manager, or public deployment hardening. Do not use port forwarding
or expose patient scans to the public internet. For remote demonstrations,
use a separately reviewed HTTPS environment with access controls and
non-sensitive, authorized demonstration data; current local instructions do
not configure such a service.

### Troubleshooting

| Symptom                                | Check                                                                                                             |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| Backend refuses to start due to secret | Allow the launcher to create the ignored backend `.env`, or set a private random secret of at least 32 characters |
| Port already in use                    | Identify the owning process and select an available port; update the frontend API URL consistently                |
| 503 during inference                   | Verify the correct checkpoint exists at the exact `backend\results` path and loads                                |
| 503 readiness                          | Check SQLite path/permissions; readiness checks database access only                                              |
| 422 model selection                    | Use exactly `syntax`, `stenosis`, or `combined`                                                                   |
| 400 upload                             | Check that the file is a decodable PNG/JPEG and its extension matches its content                                 |
| Inference fails for dimensions         | Current model path does not pad/resize before skip connections; compatible image dimensions are required          |
| Browser CORS/network error             | Verify backend is running, frontend URL matches `FRONTEND_ORIGINS`, and Vite points to the local API              |
| Database schema error                  | Back up the data and request an explicit migration; do not delete the database to bypass the guard                |
| Missing saved artifact                 | Check the selected analysis ID and whether the file exists under that analysis directory                          |

More detail is in [API_DOCUMENTATION.md](#doc-api-documentation-md),
[DATABASE_DOCUMENTATION.md](#doc-database-documentation-md), and
[TESTING_AND_VALIDATION.md](#doc-testing-and-validation-md).

---

<a id="doc-testing-and-validation-md"></a>

## TESTING_AND_VALIDATION.md

## Testing and Validation Record

### Scope and evidence standard

This report distinguishes automated tests, API checks, prior browser
automation, and unverified behavior. A successful build proves compilation,
not that every screen or workflow works. No clinical validation is claimed.
The local user's database, uploaded scans, dataset, and result files were not
reset or overwritten during this documentation pass.

### Automated checks

| Check                          | Result recorded                                                                                                                                                                     |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Backend tests                  | 12 passed in the final documentation-pass run; includes authentication, case/persistence/ownership, dashboard, PDF, and geometry cases                                              |
| Python compilation             | Passed for application and tests in the final documentation-pass run                                                                                                                |
| Frontend production build      | Passed in the final documentation-pass run                                                                                                                                          |
| Frontend lint                  | Exited successfully with 19 warnings and no errors in the final documentation-pass run; warnings included unused imports, hook dependency/state warnings, and fast-refresh warnings |
| `git diff --check`             | Passed before staging; staged documentation is checked again as part of release preparation                                                                                         |
| Frontend unit/e2e test command | No frontend test script or browser test suite is configured in `frontend/package.json`                                                                                              |

These checks must be rerun after changes. Exact commands are listed below.

### API and database checks

During this documentation pass, the FastAPI `TestClient` ran against a
temporary database/data directory:

- `GET /` returned 200 with local-running status.
- `GET /health` returned 200 with healthy status.
- `GET /api/v1/health/ready` returned 200 with database connected.
- `/openapi.json` loaded and exposed 18 `/api/v1` paths (23 operations) plus
  root/health routes.
- The temporary test database was removed when the test finished.

The installed Starlette/httpx test client emitted a deprecation warning about
its current `httpx` integration. This is a warning, not a failed API check.
Readiness validates SQLite only, not checkpoint presence.

Earlier automated backend tests used temporary databases and exercised
authentication, case ownership, schema reinitialization/persistence,
dashboard aggregation, PDF generation, and geometry edge cases. They did not
reset the default application database.

### ML and report checks

Prior local integration checks used the actual existing Syntax U-Net and
Attention U-Net V4 checkpoints with a local scan and temporary database/file
storage. Syntax, Attention, and combined inference completed; saved analysis
details and protected artifacts were retrieved after closing and reopening
the API lifespan against the same temporary storage. These tests demonstrate
that inference/persistence paths ran for the tested input. Foreground-pixel
counts and candidate counts are per-image outputs, not quality metrics.

Prior local report testing returned PDF bytes for Syntax, Attention, and
combined analyses. PDF generation read persisted selected-analysis results.
Browser-native download persistence and the contents of every exported
JSON/CSV file have not been independently verified in this documentation
pass.

Available benchmark-like figures and their provenance limitations are
documented in [MACHINE_LEARNING_DOCUMENTATION.md](#doc-machine-learning-documentation-md).
An evaluation run was deliberately not repeated because existing evaluation
scripts write to `backend/results/` and could overwrite local result artifacts.

### Browser/UI checks

Prior browser automation records report that:

- Registration and case creation were exercised against a disposable user and
  temporary backend data.
- The dashboard displayed persisted test counts and checkpoint availability.
- Theme preference survived a reload.
- Case Details selected a specific analysis ID for a PDF request; the API
  returned an `application/pdf` response.

Those checks were limited to their described screens/fixtures. The current
Case Details result panels, all upload/model flows, Grad-CAM display, every
dashboard chart, and JSON/CSV file contents were not all manually walked
through in a browser during this documentation pass. No screenshot is
presented as proof.

### Error handling and security test scope

The backend suite covers core auth and ownership behavior plus selected
database/report/geometry failures. The source validates unsupported/corrupted
image uploads and checks ownership before case-scoped reads. This record does
not claim exhaustive browser-visible error testing for every listed error.
See the endpoint-specific status behavior in
[API_DOCUMENTATION.md](#doc-api-documentation-md).

Application-level security facts:

- Case, image, analysis, artifact, geometry, Grad-CAM, and PDF operations are
  authenticated and case-owner checked.
- Passwords are hashed; refresh tokens are stored as hashes.
- Local files and SQLite are not application-encrypted.
- Access/refresh tokens are in browser localStorage.
- There is no public-deployment security assessment or clinical safety review.

### Windows startup

The existing Windows startup script and local Vite workflow were exercised in
an earlier isolated temporary-data smoke test; the API and frontend served
locally and the test data directory was removed. Graceful Ctrl+C behavior was
not independently captured in that test. Use the foreground commands in
[DEPLOYMENT_GUIDE.md](#doc-deployment-guide-md); stop both processes with Ctrl+C.

### Reproducible commands

From the repository root:

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest tests -q
Pop-Location
.\.venv\Scripts\python.exe -m compileall backend\app backend\tests
Push-Location frontend
npm run lint
npm run build
Pop-Location
git diff --check
```

For manual API validation, use the local app and a disposable test account/data
directory. Do not test by resetting or deleting the normal database.

### Remaining verification

- Complete real browser workflow from registration through a selected analysis
  and exports on the current checkout.
- Verify downloaded JSON/CSV contents match the selected case and analysis.
- Capture actual UI screenshots only after manual review.
- Test repeated-run isolation under a dedicated automated test.
- Re-run error cases in a temporary environment and record exact responses.
- Reconcile evaluation artifacts with checkpoint hashes and scripts.
- No clinical validation or clinical accuracy claim is available.

---

<a id="doc-project-completion-report-md"></a>

## PROJECT_COMPLETION_REPORT.md

## Project Completion and Verification Report

### Status

The project remains a local research application, not a clinically validated
system. The previously implemented authentication, case persistence, image
upload, model inference, artifact retrieval, history, and JSON/CSV workflow
were validated in earlier local passes. This work also adds a per-user
dashboard summary, persisted light/dark mode, and detailed selected-analysis
PDF reports. No cloud deployment or Git push was performed.

Automated checks use temporary database directories. The normal application
data directory was not opened, reset, migrated, or modified during this
documentation pass.

### Features and changes

- Added a server-generated PDF endpoint for one specific saved analysis.
- The endpoint checks authentication, case ownership, and analysis-to-case
  association before retrieving persisted data and artifacts.
- Added a PDF report selector/download action in Case Details for choosing
  among saved analyses.
- Added an authenticated dashboard summary based on persisted user-owned
  records rather than latest-case frontend summaries.
- Added a persisted application-wide light/dark preference.
- Added a read-only database inspection utility and database, setup, and PDF
  guides.
- Added ReportLab as a backend runtime dependency.
- No model/checkpoint or frontend layout replacement was made.

### Stenosis-result persistence follow-up

- Case Details now fetches the exact selected saved analysis and uses its
  stored result data for the result panels as well as the PDF request.
- New analyses persist preprocessing metadata and grayscale/normalized image
  artifacts. The pipeline records that contrast enhancement and denoising
  were not applied; it does not invent or reconstruct missing historical
  stages.
- Stenosis-only analyses keep Attention U-Net V4 as the primary candidate
  output and use the Syntax U-Net mask as the explicitly attributed vessel
  geometry source when its checkpoint is available. If unavailable, the
  presentation includes an explicit reason instead of fabricated geometry.
- New results include Attention-mask postprocessing, Syntax-derived centerline
  and pixel geometry, and centerline overlays on the original image and the
  cleaned vessel mask. Empty masks now produce empty geometry results safely.
- No database schema change or migration was needed. Historical analyses
  without these persisted artifacts remain unavailable rather than being
  silently rerun.

### Local API surface

The relevant local endpoints use the `/api/v1` prefix:

- Authentication: `POST /auth/register`, `/auth/login`, `/auth/refresh`,
  `/auth/logout`; current user: `GET /users/me`.
- Cases: `GET`/`POST /sql/cases`, `GET`/`PATCH`/`DELETE
/sql/cases/{case_id}`.
- Images: `POST`/`GET /sql/cases/{case_id}/images` and
  `GET /sql/cases/{case_id}/images/{image_id}`.
- Analyses: `POST`/`GET /sql/cases/{case_id}/analyses`,
  `GET /sql/cases/{case_id}/analyses/{analysis_id}`, protected artifact
  retrieval below `/artifacts/{artifact_name}`, and geometry actions below
  `/geometry/{operation}`.
- PDF: `GET
/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf`.

### Database architecture

- Default database: `backend\data\artery_segmentation.db`.
- Configured through `DATABASE_URL`, or `ARTERY_DATA_DIR` when using the
  default database filename.
- Tables: `schema_versions`, `users`, `refresh_tokens`, `cases`,
  `uploaded_images`, `analyses`, `segmentation_results`, `geometry_results`,
  and `stenosis_results`.
- Uploads and result images live under `backend\data\uploads` and
  `backend\data\results`.
- See [DATABASE_GUIDE.md](#doc-database-guide-md) for exact schema details,
  read-only inspection, DB Browser instructions, and backup/restore procedure.

### PDF workflow

- Endpoint: `GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf`.
- Frontend: Case Details -> **Analysis for PDF report** -> select analysis ->
  **Download PDF Report**.
- Content is sourced from the selected analysis's saved database records and
  associated artifacts; report generation does not rerun inference.
- Missing/unsafe image artifacts are omitted and identified, while saved
  textual and structured results can still be included.
- See [PDF_REPORT_GUIDE.md](#doc-pdf-report-guide-md).

### Verification record

#### Passed

- Backend automated suite: **12 passed**, including auth, case ownership,
  persistence, dashboard aggregation/isolation, and PDF
  response/content/ownership checks, plus empty-mask and invalid-mask geometry
  cases. One Starlette/httpx deprecation warning was emitted by the installed
  test client. `pytest` is declared in
  `backend\requirements-dev.txt`.
- Follow-up real model/API persistence run: Syntax, Attention U-Net V4, and
  combined analyses completed using existing checkpoints and an available
  local PNG scan, with an isolated temporary
  database and data directory. Syntax produced 15,043 foreground pixels;
  Attention produced 6,234 and 15 candidate regions. The analysis detail
  endpoints returned the persisted preprocessing and geometry after the API
  lifespan was closed and reopened against the same temporary database.
  Protected preprocessing, segmentation,
  localization, and centerline overlay artifacts returned successfully.
  Stenosis-only centerline data explicitly identified Syntax U-Net as its
  source. Temporary database/storage were removed; the original scan and
  checkpoints were not modified. These outputs do not establish clinical
  accuracy.
- Real model and PDF integration: Syntax, Attention/stenosis, and combined
  inference all completed using existing checkpoints and an available local
  scan, with an isolated temporary
  database and data directory. All three analyses persisted a 512x512 output.
  Syntax produced 20,324 foreground pixels; Attention/stenosis produced 7,842
  and 7 candidates; combined produced 20,324 and 7 candidates. The selected
  analysis report endpoint returned valid PDF bytes for each: 768,651 bytes
  (6 embedded images), 950,198 bytes (5 images), and 1,397,034 bytes (10
  images), respectively. Temporary data was discarded.
- Dashboard browser check: created a disposable account, registered a case
  through the existing UI, and revisited the dashboard. It displayed **1
  persisted case**, **0 scans**, **0 analyses**, and **2/2 checkpoints** from
  the isolated backend. The first render exposed a `ReferenceError: Target is
not defined`; adding the missing `Target` icon import fixed it, and the
  dashboard rendered successfully on the hot reload. The account, case, and
  database were removed with the isolated test directory.
- Windows startup smoke test: `backend\start_local.ps1` started the API with a
  unique temporary `ARTERY_DATA_DIR`; `GET /health` returned
  `{"status":"healthy"}`. Vite served the login page on port 5173. Both test
  servers were stopped, the temporary directory was removed, and ports 8000
  and 5173 were confirmed free. Ctrl+C graceful shutdown was not independently
  exercised.
- Browser UI check: registered a disposable account, created a disposable
  case, displayed two distinct saved-analysis options, selected an analysis,
  and triggered the report request. The selected ID was used in the URL and
  returned **200 `application/pdf`** (10,576 bytes). This UI selector test used
  explicitly labeled failure fixtures; it did not claim inference.
- Browser theme check: the login-page toggle switched the document theme and
  body background to dark mode; both the theme attribute and `arteryai-theme`
  preference remained dark after a page reload. Other pages and full browser
  restart behavior were not checked.
- Database inspector: passed against an isolated temporary database containing
  test-only records; confirmed schema/relationships/counts, hid credential
  values, and left the database file unchanged. Against the actual default
  path, it exited with the expected “not found” error and did not create a DB.
- Frontend production build: **passed**.
- Frontend lint: **passed with 19 warnings and no errors**. Warnings include
  unused imports, effect-state/dependency warnings, and fast-refresh warnings;
  no lint errors were reported.
- Python compilation and `git diff --check`: **passed**.

The browser automation confirmed the PDF HTTP response and the front-end
selected-analysis request. Its native download-event capture timed out, so a
file appearing in the browser's Downloads folder was **not independently
verified**. The client uses a browser Blob download link after a successful
PDF response.

Previously reported local end-to-end validations used the real existing
Syntax U-Net and Attention U-Net V4 checkpoints and an available PNG scan.
Those prior results do not establish clinical accuracy or clinical validation.

For exact Windows dependency installation, startup, and shutdown commands, see
[LOCAL_SETUP.md](#doc-local-setup-md). Database, upload, and result paths and the
safe backup/restore procedure are in [DATABASE_GUIDE.md](#doc-database-guide-md).

### Files changed during earlier implementation work

- `backend\app\services\pdf_reports.py`
- `backend\app\routes\analyses.py`
- `backend\requirements.txt`
- `backend\inspect_database.py`
- `backend\tests\test_api.py`
- `frontend\src\services\caseService.js`
- `frontend\src\pages\CaseDetails.tsx`
- `LOCAL_SETUP.md`
- `DATABASE_GUIDE.md`
- `PDF_REPORT_GUIDE.md`
- `PROJECT_COMPLETION_REPORT.md`
- `PROJECT_AUDIT.md`
- `backend\app\routes\dashboard.py`
- `backend\app\main.py`
- `backend\requirements-dev.txt`
- `frontend\src\services\dashboardService.js`
- `frontend\src\pages\Dashboard.jsx`
- `frontend\src\context\ThemeContext.jsx`
- `frontend\src\components\ThemeToggle.jsx`
- `frontend\src\main.jsx`
- `frontend\src\components\Navbar.jsx`
- `frontend\src\layouts\AuthLayout.jsx`
- `frontend\src\index.css`
- `frontend\index.html`

#### Earlier stenosis-results persistence follow-up files

- `backend\app\services\segmentation.py`
- `backend\app\services\persistent_analysis.py`
- `backend\app\services\postprocessing.py`
- `backend\app\services\centerline.py`
- `backend\tests\test_geometry_processing.py`
- `frontend\src\services\caseService.js`
- `frontend\src\context\CaseContext.jsx`
- `frontend\src\pages\CaseDetails.tsx`
- `PROJECT_AUDIT.md`
- `PROJECT_COMPLETION_REPORT.md`

### Known limitations and unverified items

- Case Details now fetches and maps the selected analysis for its result
  panels, but this follow-up verified the actual API response and frontend
  production build, not a manual browser rendering of these updated panels.
- The default persistent database file was absent during this task. Normal
  backend startup initializes it at the documented path; a real user's
  existing database was not available for a production-data PDF check.
- Native browser file persistence and PDF rendering in a dedicated PDF viewer
  were not independently tested.
- Fresh Grad-CAM generation was not performed for this PDF test; its saved
  artifacts are included when present.
- The current workflow accepts PNG/JPG/JPEG, not DICOM/TIFF.
- Geometry and stenosis outputs are experimental and pixel-based.
- No real patient/case data was inserted into or exported from the absent
  default workspace database during this task.
- Cloud/Render API behavior is outside this local-only change.

### Final documentation and release audit

The requested root documentation has been added or updated:

- `README.md`
- `PROJECT_DOCUMENTATION.md`
- `SYSTEM_ARCHITECTURE.md`
- `API_DOCUMENTATION.md`
- `MACHINE_LEARNING_DOCUMENTATION.md`
- `DATABASE_DOCUMENTATION.md`
- `DEPLOYMENT_GUIDE.md`
- `TESTING_AND_VALIDATION.md`
- `PROJECT_COMPLETION_REPORT.md`
- `VIVA_PREPARATION.md`

The existing `PROJECT_AUDIT.md`, `LOCAL_SETUP.md`, `DATABASE_GUIDE.md`,
`PDF_REPORT_GUIDE.md`, and frontend README were also reconciled with the
current local implementation. The API health/readiness and local OpenAPI
contract were checked with a temporary database; both health endpoints
returned HTTP 200. No evaluation script was rerun because it writes into the
existing ignored results directory.

#### Evaluation evidence and limitations

- The V4 training metadata records 35 epochs and best validation Dice
  `0.3074962773483829`; the V4 training source and checkpoint fingerprint are
  unavailable.
- A local V4 candidate test report records precision `0.0079`, recall
  `0.0544`, and F1 `0.0138` on 300 test images using bounding-box matching at
  IoU 0.50. This is weak candidate detection and not clinical performance.
- A separate validation report does not identify its checkpoint version and
  is not attributed to the current V4 checkpoint.
- No clinical validation is claimed. The Syntax checkpoint has no verified
  benchmark metric in the inspected artifacts.

#### Readiness assessment

The project is suitable for a **local research/demo workflow with existing
checkpoints**, subject to the stated setup and data limitations. It is not
100% complete: full browser verification of every page and export, V4 training
reproducibility, database restore drill on real data, clinical evaluation,
DICOM support, and public deployment hardening remain outstanding. Prior
cloud case API HTTP 503 behavior remains separate from the local application.

The exact files included in the release commit and the local commit hash are
recorded in the accompanying final response and Git history. No push is
performed.

---

<a id="doc-viva-preparation-md"></a>

## VIVA_PREPARATION.md

## Viva Preparation

### Project overview

1. **What is the project?**<br>
   ArteryAI is a local research/demo application that manages angiography
   cases, runs existing segmentation checkpoints, and displays saved
   image-derived results.

2. **What problem does it address?**<br>
   It provides a consistent software workflow for storing scans, invoking
   segmentation models, and reviewing their visual outputs and experimental
   geometry.

3. **Is it a diagnostic system?**<br>
   No. The models and measurements are not clinically validated and must not
   be used to diagnose or direct treatment.

4. **What are the main objectives?**<br>
   Integrate a React UI with a local FastAPI service, preserve case/analysis
   records in SQLite, run existing Syntax and Attention U-Nets, and retrieve
   saved outputs later.

5. **What is the high-level architecture?**<br>
   React/Vite calls FastAPI over HTTP. FastAPI authenticates users, checks case
   ownership, uses SQLAlchemy/SQLite for metadata, and writes image artifacts
   to local storage. PyTorch performs CPU inference.

6. **Why use a local backend?**<br>
   The local workflow can operate independently of the earlier deployed case
   API blocker and can store records in a workstation-controlled SQLite
   database.

7. **Which frontend technologies are used?**<br>
   React 19, Vite 8, React Router, Axios, Tailwind CSS, and Lucide icons.

8. **Which backend technologies are used?**<br>
   FastAPI, Pydantic, SQLAlchemy, and SQLite, with PyTorch/OpenCV and
   supporting image-processing packages.

### API, authentication, and data

9. **How does the frontend communicate with the backend?**<br>
   It calls the configured local API base URL and sends bearer tokens on
   protected operations.

10. **How does registration work?**<br>
    The client sends name, email, and password. The backend normalizes the
    email, validates the fields, hashes the password, and returns a profile.
    Login is a separate request.

11. **How are passwords stored?**<br>
    As salted PBKDF2-HMAC-SHA256 hashes with 600,000 iterations, not plaintext.

12. **What does login return?**<br>
    `access_token`, `refresh_token`, `expires_in` in seconds, and `token_type`.

13. **How are refresh tokens handled?**<br>
    The backend stores only their SHA-256 hashes, rotates a valid token during
    refresh, and rejects expired/revoked/reused tokens.

14. **What happens on logout?**<br>
    The backend revokes the user's refresh tokens and increments the account's
    token version so prior access tokens are invalidated.

15. **Where does the frontend store tokens?**<br>
    Browser localStorage. This supports refresh persistence, but tokens are
    accessible to same-origin JavaScript; HttpOnly cookies are not used.

16. **How are cases isolated between users?**<br>
    Protected routes resolve the authenticated user and filter each case and
    analysis operation by ownership. Another user's case is returned as not
    found.

17. **Which IDs are numeric?**<br>
    Case, image, and analysis IDs are database integers. User IDs are strings.
    The presentation layer also contains a string `caseId`, so clients should
    use the documented contract rather than assuming every ID has one type.

18. **Which database is used?**<br>
    SQLite through SQLAlchemy. The default file is
    `backend\data\artery_segmentation.db`.

19. **How many database tables are present?**<br>
    Nine: schema versions, users, refresh tokens, cases, uploaded images,
    analyses, segmentation results, geometry results, and stenosis results.

20. **How is the database initialized?**<br>
    Startup uses a schema-version guard and SQLAlchemy `create_all` for missing
    tables. It refuses an unversioned non-empty database or unsupported
    version; it does not drop/reset data.

21. **Are image bytes stored in SQLite?**<br>
    No. SQLite stores metadata and relative paths; scans and result artifacts
    are files under the configured data directory.

22. **How should data be backed up?**<br>
    Stop the backend and copy the SQLite database, uploads, and results
    together to a protected location. Test restoration in a separate
    directory before replacing normal data.

23. **What formats can users upload?**<br>
    Decodable PNG and JPEG only. DICOM and TIFF are not supported.

24. **What upload limits are enforced?**<br>
    25 MiB, 8192 pixels per dimension, and 40 million pixels.

### Models and processing

25. **What models are used at runtime?**<br>
    Syntax U-Net for vessel masks/geometry and Attention U-Net V4 for
    stenosis-region segmentation/candidates.

26. **What is the Syntax U-Net architecture?**<br>
    A three-level encoder-decoder with convolutional blocks, max pooling,
    transposed-convolution upsampling, concatenated skip connections, and a
    one-channel output.

27. **What is different about Attention U-Net?**<br>
    It applies attention gates to the skip features before decoder
    concatenation, helping the model weight spatial features. This does not
    establish clinical accuracy.

28. **What are the channel widths?**<br>
    Encoder widths are 16, 32, and 64 channels, with a 128-channel bottleneck.

29. **How is an input prepared?**<br>
    It is decoded as grayscale, converted to `float32`, divided by 255, and
    expanded with batch/channel dimensions.

30. **Does preprocessing use CLAHE or denoising?**<br>
    Not in the runtime path examined. It records that contrast enhancement and
    denoising were not applied.

31. **What thresholds are used?**<br>
    Syntax U-Net uses 0.50; Attention U-Net V4 uses 0.20 after sigmoid.

32. **What does the combined option do?**<br>
    It runs both models on one scan and persists both models' outputs under
    one analysis record.

33. **How are masks and overlays saved?**<br>
    Each analysis gets its own directory with binary mask PNGs, scaled
    probability-map PNGs, overlays, preprocessing views, and optional geometry
    or Grad-CAM artifacts.

34. **Are the probability maps calibrated confidence?**<br>
    No. They are model outputs; the saved PNG is an 8-bit visualization and
    candidate values are not calibrated probabilities of disease.

35. **How are postprocessed masks produced?**<br>
    A 3×3 elliptical closing is applied and connected components smaller than
    20 pixels are removed.

36. **How are Attention candidates extracted?**<br>
    Eight-connected components are extracted from the thresholded mask, with
    a default minimum area of 10 pixels. Each has a box, centroid, area, and
    summary probability values.

37. **How is the centerline calculated?**<br>
    The cleaned Syntax mask is skeletonized into a one-pixel centerline.

38. **How are branches represented?**<br>
    Skeleton pixels become graph nodes; paths are traced between endpoint and
    junction regions.

39. **How are diameters estimated?**<br>
    The distance transform estimates local radius to the nearest background
    pixel; twice that value is reported as diameter in pixels.

40. **How is narrowing estimated?**<br>
    The pipeline smooths branch diameters, compares a local minimum with
    median reference windows on both sides, then calculates a percentage
    reduction.

41. **Are measurements in millimeters?**<br>
    No. They are pixel-based because the application does not read or apply
    physical pixel spacing.

42. **How are severity labels assigned?**<br>
    Provisional bands classify narrowing below 25% as normal, then mild,
    moderate, severe, and critical bands. These bands are engineering
    settings, not clinical criteria.

43. **What is Grad-CAM used for?**<br>
    It produces an experimental activation visualization for Attention U-Net
    V4 using `dec2` features and a top-1%-probability target.

44. **Does Grad-CAM explain a clinical decision?**<br>
    No. It is an exploratory visualization and does not prove that the model
    localized disease correctly.

45. **What if a checkpoint is missing?**<br>
    The API reports an explicit failure (503 for a missing required
    checkpoint); it does not create a mock prediction.

46. **Can every upload be inferred?**<br>
    No. The upload decoder limits formats/size, and the current U-Net path does
    not pad or resize before skip connections. Unusual dimensions can fail
    during inference.

### Evaluation and quality

47. **What does the V4 training metadata report?**<br>
    It records 35 epochs and best validation Dice `0.3074962773483829`. This
    is training-time validation metadata, not an independent test result.

48. **What does the V4 candidate test report show?**<br>
    The local artifact reports 300 test images, 386 annotations, 2,667
    candidates, 21 true positives, 2,646 false positives, and 365 false
    negatives at IoU 0.50; precision 0.0079, recall 0.0544, and F1 0.0138.

49. **How should the candidate mean IoU be interpreted?**<br>
    The recorded 0.6105 is the mean IoU among matched boxes only, not overall
    segmentation quality. It should be reported together with the very low
    precision/recall/F1.

50. **Are the V4 results reproducible from the repository alone?**<br>
    Not fully. The matching V4 training script and checkpoint fingerprint were
    not found, and the dataset is not included.

51. **Are V1/V3 validation scores V4 scores?**<br>
    No. They are historical model-specific reports and must not be conflated
    with the runtime V4 checkpoint.

52. **What does the local API health check prove?**<br>
    `/health` confirms the API responds; `/api/v1/health/ready` checks SQLite
    connectivity. Neither proves checkpoints load or inference works.

53. **What tests exist?**<br>
    The backend has pytest tests for authentication, case/persistence/
    ownership, dashboard, PDF, and geometry behavior. The frontend package
    exposes build/lint scripts but no dedicated unit/e2e test script.

54. **What is the frontend lint status?**<br>
    The latest recorded lint run exited successfully with 19 warnings and no
    errors. The warnings should be reviewed separately.

### Limitations and future work

55. **Does the project support DICOM or 3D volumes?**<br>
    No. The current workflow accepts 2D PNG/JPEG images only.

56. **Can it be exposed directly to the internet?**<br>
    No. The default is loopback-only, and public deployment hardening, TLS,
    rate limiting, and production secrets management are not configured.

57. **How does the PDF report avoid mixing analyses?**<br>
    It receives both case and analysis IDs, verifies their relationship and
    ownership, then reads that selected analysis's saved result summary and
    artifacts without rerunning inference.

58. **What happens if an artifact is missing?**<br>
    Protected artifact retrieval returns 404. PDF generation omits unavailable
    or unsafe images and may still include persisted structured information.

59. **What is the main model-evaluation limitation?**<br>
    The available V4 candidate test report has weak detection precision and
    recall; some validation artifacts lack checkpoint provenance. There is no
    clinical validation.

60. **What should be done before clinical use?**<br>
    This prototype should not be used clinically. Any future clinical
    direction would require qualified clinical oversight, independently
    designed validation, calibrated measurements, regulatory/privacy review,
    secure deployment, and extensive safety testing.

---

<a id="doc-project-audit-md"></a>

## PROJECT_AUDIT.md

## Project Feature Audit and Implementation Plan

### Scope and evidence

This audit reflects the current repository and its local validation evidence.
It distinguishes source-code presence from verified runtime behavior. The
working tree already contained local authentication, persistence, case, and ML
changes before this audit; those changes are preserved. The dashboard summary,
persisted theme switch, and expanded selected-analysis PDF described below have
since been implemented and exercised locally.

| Module                           | Required feature                                               | Actual implementation and evidence                                                                                                                                                                                                                                                                                                                                                                                        | Status                                                              | Required action                                                                                                         |
| -------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| Project foundation               | Existing React and FastAPI application                         | React/Vite routes are in `frontend/src/App.jsx`; FastAPI registers local routers in `backend/app/main.py`.                                                                                                                                                                                                                                                                                                                | IMPLEMENTED AND VERIFIED                                            | Keep existing stack and routes.                                                                                         |
| Authentication                   | Registration, login, refresh, logout, profile                  | Local JWT/token endpoints are in `backend/app/routes/auth.py` and `users.py`; frontend services persist/refresh tokens. Backend tests cover registration, login, refresh rotation, logout, password hashing, and token hashing.                                                                                                                                                                                           | IMPLEMENTED AND VERIFIED                                            | Retain; continue owner-scoping checks.                                                                                  |
| Access control                   | Protected API and case ownership                               | Local case, analysis, image, and report routes use the authenticated user and ownership helpers. API tests verify one user's case is unavailable to another.                                                                                                                                                                                                                                                              | IMPLEMENTED AND VERIFIED                                            | Keep all new aggregate queries user-scoped.                                                                             |
| Patient records and roles        | Patient entities, role-based access                            | The schema has `users` and user-owned `cases`; no patient entity or role model/API is present.                                                                                                                                                                                                                                                                                                                            | NOT IMPLEMENTED                                                     | Do not invent patient data or role behavior.                                                                            |
| Case management                  | Create, list, retrieve, update, delete, persistence            | SQLAlchemy `Case` model and `/sql/cases` CRUD routes exist. Temporary-DB tests cover CRUD, ownership, FK behavior, and preservation on reinitialization.                                                                                                                                                                                                                                                                  | IMPLEMENTED AND VERIFIED                                            | Keep destructive case deletion explicit and ownership-checked.                                                          |
| Image upload                     | Validate and persist supported scans                           | Local image routes store decoded PNG/JPG/JPEG files and metadata; configured limit is 25 MiB.                                                                                                                                                                                                                                                                                                                             | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Continue negative upload/error testing; do not claim DICOM support.                                                     |
| Preprocessing                    | Model input preparation and persisted stages                   | `segmentation.py` loads grayscale pixels and normalizes to `[0,1]`; each new analysis saves per-analysis grayscale/normalized artifacts and preprocessing metadata. Contrast enhancement and denoising are explicitly not applied. Real API inference and protected artifact retrieval were verified.                                                                                                                     | IMPLEMENTED AND VERIFIED (API-level)                                | Keep historical analyses without saved stages clearly marked unavailable; do not reconstruct them.                      |
| DICOM and 3D                     | Medical DICOM metadata, volume support                         | Allowed formats and inference path support PNG/JPG/JPEG 2D only.                                                                                                                                                                                                                                                                                                                                                          | NOT IMPLEMENTED                                                     | Requires a designed, tested DICOM/3D pipeline and dependencies.                                                         |
| Syntax U-Net                     | Checkpoint loading, segmentation, mask and overlay persistence | Real Syntax inference completed through the authenticated API using the existing checkpoint and an existing scan, with temporary database/storage. The result and protected mask/overlay artifacts were retrieved after closing and reopening the API lifespan against the same temporary database.                                                                                                                       | IMPLEMENTED AND VERIFIED (local inference; not clinical validation) | Preserve weights; do not infer clinical accuracy from a per-image result.                                               |
| Attention U-Net V4               | Checkpoint loading, segmentation, probability map and overlay  | Real Attention U-Net V4 inference completed through the authenticated API using the existing checkpoint. Its mask, probability output, candidate extraction, and localized artifact were saved and retrieved from temporary storage.                                                                                                                                                                                      | IMPLEMENTED AND VERIFIED (local inference; not clinical validation) | Preserve weights; describe probabilities as uncalibrated model outputs.                                                 |
| Combined workflow                | Run both existing models and persist separate outputs          | Real combined inference completed through the authenticated API; the saved analysis contains separate Syntax and Attention outputs and remains retrievable after closing and reopening the API lifespan against the same temporary database.                                                                                                                                                                              | IMPLEMENTED AND VERIFIED (local inference; not clinical validation) | Preserve per-analysis artifact scoping.                                                                                 |
| Stenosis candidates              | Extract and localize model candidates                          | Attention U-Net V4 probability/mask output is converted to connected-component candidates and localized; values are experimental and not a separately validated detector.                                                                                                                                                                                                                                                 | EXPERIMENTAL                                                        | Label candidates and probabilities as experimental model outputs, not diagnoses or calibrated confidence.               |
| Vessel geometry                  | Centerline, branches, diameters, persistence                   | Syntax U-Net supplies the vessel mask used for centerline and diameter geometry, including during stenosis-only analyses when its checkpoint is available. The Attention output remains a candidate-region mask. New analyses persist cleaned masks and centerline overlays on both the original image and cleaned Syntax mask; geometry provenance is explicit. No physical calibration is recorded.                     | EXPERIMENTAL; API persistence verified                              | Preserve pixel units; do not convert to millimetres or misattribute Attention candidates as vessel geometry.            |
| Stenosis measurements            | Diameter-derived percentage and severity                       | `stenosis_measurement.py` computes experimental pixel narrowing and `severity_classification.py` uses provisional thresholds marked not clinically validated.                                                                                                                                                                                                                                                             | EXPERIMENTAL                                                        | Reports must label the estimate and provisional category explicitly; no clinical severity chart.                        |
| Explainability                   | Grad-CAM and attention                                         | Grad-CAM generation is implemented for Attention U-Net V4, persists heatmap/overlay, and is labelled experimental. It does not prove clinical localization.                                                                                                                                                                                                                                                               | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Include only saved artifacts for the selected analysis and disclose limitations.                                        |
| Training and evaluation          | Training scripts, datasets, checkpoints, reproducible metrics  | Numerous training/evaluation scripts and checkpoints exist. `attention_unet_v4_training.json` reports best validation Dice `0.307496...`; this differs from some previously quoted summary metrics and must not be silently conflated with test results.                                                                                                                                                                  | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Identify dataset, split, threshold, and aggregation before displaying metrics. Do not retrain or overwrite checkpoints. |
| PDF reporting                    | Selected-analysis report and artifacts                         | Authenticated endpoint validates case ownership and analysis association. Reports use that analysis's persisted rows and artifacts, include artery-health and candidate assessments, pixel geometry, an explicit experimental-results disclaimer, and omit unavailable measurements. Automated report tests and real Syntax-only, Attention-only, and combined reports passed using temporary storage.                    | IMPLEMENTED AND VERIFIED                                            | Keep outputs explicitly non-clinical and tied to the selected analysis.                                                 |
| PDF visualization                | Original and analysis-specific real artifacts                  | Selected-analysis PDFs embed actual available originals, masks, overlays, probability maps, centerline/localization, and Grad-CAM where saved. Real inference reports embedded images for all three modes. Preprocessed image and diameter plot are not generated by the current pipeline; native browser download saving was not independently verified.                                                                 | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Do not imply missing visualizations exist; retain exact-analysis scoping.                                               |
| JSON/CSV exports                 | Persisted analysis and stenosis exports                        | Case Details exports persisted geometry/stenosis result data; export actions are implemented in the existing UI.                                                                                                                                                                                                                                                                                                          | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Keep selected case/analysis association and omit unavailable values.                                                    |
| Dashboard statistics             | Actual per-user cases, scans, and all analyses                 | Authenticated `/api/v1/dashboard/summary` aggregates user-owned cases, image metadata, all analyses, completed outputs, candidates, and checkpoint availability. Temporary-database tests verify counts and user isolation. Browser validation registered a disposable user, created a persisted case through the UI, and confirmed the dashboard displayed one case, zero scans/analyses, and two available checkpoints. | IMPLEMENTED AND VERIFIED                                            | Keep summary queries owner-scoped and sourced from persisted rows.                                                      |
| Dashboard charts                 | Activity and workflow distributions                            | Dashboard presents seven-day activity and workflow/status counts from persisted analysis records, including repeated runs, with empty and error states.                                                                                                                                                                                                                                                                   | IMPLEMENTED AND VERIFIED                                            | Do not present unverified model benchmark metrics as dashboard facts.                                                   |
| Model-performance dashboard      | Verified benchmark metrics                                     | UI intentionally withholds metrics pending verification; result files exist but validation and test figures need reconciliation before presentation.                                                                                                                                                                                                                                                                      | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Do not display model scores until the evaluation split and aggregation are confirmed.                                   |
| Theme                            | Application-wide light/dark switch and persistence             | Shared theme context/toggle applies the persisted `arteryai-theme` preference to authentication and protected screens; an early document script applies it before React renders. Browser verification confirmed the login-page toggle changed the theme and body background, and the dark preference survived a reload.                                                                                                   | IMPLEMENTED AND VERIFIED                                            | Retain visual contrast review on other pages as part of UI work.                                                        |
| Case History and Details         | API-backed cases and selected historical analysis              | Case Details now loads the selected analysis detail from the API and uses that analysis for result panels and PDF requests. Detail retrieval after reopening the API lifespan was verified; production build passed. Full visual browser verification of the updated result panels remains pending.                                                                                                                       | IMPLEMENTED; API-VERIFIED, UI-VISUAL CHECK PENDING                  | Do not claim browser-screen verification based on compilation alone.                                                    |
| Notifications                    | Persisted event notifications                                  | No notification API, persistence model, or notification screen is registered.                                                                                                                                                                                                                                                                                                                                             | NOT IMPLEMENTED                                                     | Implement only if supported by actual application events; no clinical alerts.                                           |
| Model management                 | Checkpoint/version registry and comparison screen              | Checkpoint files and training/evaluation artifacts exist locally; no authenticated model registry/comparison UI/API exists.                                                                                                                                                                                                                                                                                               | PARTIALLY IMPLEMENTED                                               | Report only metadata actually present; avoid invented version/deployment status.                                        |
| Database                         | SQLite schema, relationships, and restart-safe initialization  | Nine SQLAlchemy tables, ownership/FK relationships, schema versioning, non-destructive initialization, and temporary-DB persistence tests exist. The default workspace database file was absent during the prior validation.                                                                                                                                                                                              | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Preserve the configured database and verify the actual data directory on the user's machine.                            |
| Database inspection and recovery | Read-only inspection and backup/restore procedure              | Read-only inspector and backup/restore instructions are documented; relative database URLs are rejected by the inspector. No full restore drill against user data was performed.                                                                                                                                                                                                                                          | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Keep inspection read-only; validate restores in a separate directory.                                                   |
| Local startup                    | Windows backend/frontend startup                               | The Windows backend script started successfully against an isolated temporary data directory; `GET /health` returned `{"status":"healthy"}`. Vite served the login page locally. Both listeners were stopped and temporary data removed; graceful Ctrl+C behavior was not independently tested.                                                                                                                           | IMPLEMENTED BUT NOT FULLY VERIFIED                                  | Verify foreground Ctrl+C shutdown and dashboard rendering against a live local API.                                     |
| Cloud integration                | Deployed case API                                              | Earlier deployed case calls returned HTTP 503; this local-only audit does not change or deploy cloud services.                                                                                                                                                                                                                                                                                                            | BLOCKED BY MISSING DATA OR DEPENDENCY                               | Backend administrator must repair deployed persistence; local work remains independent.                                 |

### Documentation audit addendum

The root documentation set now covers the local implementation, active API,
database, Windows startup, ML methods, available evaluation evidence, and
verification limits. The active application registers 18 `/api/v1` paths
(23 HTTP operations); older route modules are not mounted by `main.py`.

The local V4 metadata records a best validation Dice of `0.3074962773483829`,
but the matching training source and checkpoint hash were not found. A
workspace candidate-evaluation artifact for the V4 test split records 300
images, 386 annotations, 2,667 candidates, 21 true positives, 2,646 false
positives, 365 false negatives, precision 0.0079, recall 0.0544, and F1
0.0138 at IoU 0.50. These figures are candidate-box metrics, not clinical or
pixelwise segmentation performance. The output artifact is in the ignored
results directory and was not regenerated because the evaluation script
overwrites it.

The separate validation summary does not identify a checkpoint/version and
is not attributed to the current V4 weights. Runtime inference was previously
verified with the real local checkpoints in temporary storage; full manual
browser verification of every screen and export remains incomplete.

See [MACHINE_LEARNING_DOCUMENTATION.md](#doc-machine-learning-documentation-md)
for the evaluation caveats and
[TESTING_AND_VALIDATION.md](#doc-testing-and-validation-md) for the exact
verified/unverified boundary.

### Remaining verification and product gaps

1. The updated backend suite, frontend production build/lint, Python compilation, and whitespace checks passed in the latest validation; rerun them after future code changes.
2. Verify graceful Ctrl+C shutdown using the documented Windows workflow without touching any existing database.
3. Updated Case Details selected-analysis output has not been manually verified in a browser; the frontend production build and actual API data path were verified separately.
4. The native browser PDF download event was not independently verified; an HTTP PDF response does not prove a file was saved.
5. Do not claim clinical validity, millimetre measurements, DICOM/3D support, patient/role management, notifications, model registry, or reconciled benchmark performance; those are not implemented or validated.
6. Keep the deployed case-API HTTP 503 blocker separate; no cloud changes are included here.

---

<a id="doc-local-setup-md"></a>

## LOCAL_SETUP.md

## Local Windows Setup

This guide runs the existing React frontend and FastAPI backend locally. It
does not use the Render deployment and does not reset or migrate existing data.

### Requirements

- Windows 10/11 with PowerShell
- Python 3.10 or later
- Node.js 20.19+ or 22.12+ and npm (Vite 8 requirement)
- The existing checkpoints:
  - `backend\results\unet_syntax_improved.pth`
  - `backend\results\attention_unet_stenosis_v4.pth`

The current Python environment is the repository-root `.venv`. For a fresh
checkout, create it from the repository root:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

Install frontend packages in a second terminal:

```powershell
Set-Location frontend
npm ci
```

### Configuration and database initialization

The backend reads `backend\.env`. The startup script creates it with a local
random `JWT_SECRET_KEY` if no key has been configured, then retains that key
across restarts. Do not copy the backend signing key into frontend variables.
`backend\.env.example` lists supported settings without real credentials.

By default, the database is
`backend\data\artery_segmentation.db`; uploads and generated artifacts are
stored in `backend\data\uploads` and `backend\data\results`. On first startup,
the backend creates the data directories and missing SQLite tables without
deleting existing records. An unsupported or unversioned non-empty database is
not reset; startup stops and reports that an explicit migration is needed.
See [DATABASE_GUIDE.md](#doc-database-guide-md) for access and backup procedures.

Accepted scan formats are decoded PNG/JPG/JPEG up to 25 MiB. DICOM and TIFF are
not supported by the current upload workflow.

### Start the application

Open two PowerShell terminals at the repository root.

**Terminal 1 - backend**

```powershell
.\backend\start_local.ps1
```

The backend binds to `http://127.0.0.1:8000`; API documentation is at
`http://127.0.0.1:8000/docs`. Startup errors are printed in this terminal.

**Terminal 2 - frontend**

```powershell
Set-Location frontend
npm run dev -- --host 127.0.0.1
```

Open the URL Vite prints, normally `http://127.0.0.1:5173`. The checked-in
`frontend\.env.example` points to the local backend with mock mode disabled.
Use `frontend\.env.local` for machine-specific overrides.

### Stop the application

Press **Ctrl+C** in the frontend terminal, then press **Ctrl+C** in the backend
terminal. Wait for each foreground process to return to the PowerShell prompt
before closing the terminal. Do not use a process-name-wide kill command; it
could stop unrelated Python processes.

The startup script runs Uvicorn in the foreground and does not create a PID
file. A separate stop script is therefore not provided.

### Troubleshooting

- **Backend reports a short/empty signing secret:** let the startup script
  create `backend\.env`, or set a private random `JWT_SECRET_KEY` of at least
  32 characters in that file. Do not share it.
- **Port 8000 or 5173 is occupied:** close the app instance that owns that port
  or choose a free port; keep the frontend API URL pointed at the backend.
- **Missing checkpoint:** restore the existing checkpoint in the listed
  location. Inference fails explicitly when a checkpoint is absent.
- **Database inspection:** from the repository root run
  `.\.venv\Scripts\python.exe backend\inspect_database.py`. The utility opens
  SQLite read-only and refuses to create a missing database.
- **Missing or incompatible SQLite schema:** back up the database and consult
  the backend administrator for an explicit migration. Do not delete the
  database or change its schema manually to bypass the startup guard.
- **PDF download fails:** check the backend terminal and verify that the
  selected case and analysis belong to the signed-in user. Missing visual
  artifacts are omitted and identified in the PDF; report-generation errors
  are surfaced in Case Details.

### Local data handling

Keep the database, `uploads`, and `results` directories together when backing
up or restoring the application. Do not place the database in a temporary
directory for normal use. Model measurements and stenosis classifications are
experimental and are not clinically validated.

---

<a id="doc-database-guide-md"></a>

## DATABASE_GUIDE.md

## SQLite Database Guide

### Location, creation, and persistence

The portable default path is:

```text
backend\data\artery_segmentation.db
```

The portable path is `backend\data\artery_segmentation.db`. Configuration is in
`backend\app\core\config.py`:

1. A non-empty `DATABASE_URL` selects the SQLite database file.
2. Otherwise, `ARTERY_DATA_DIR` selects the data directory and the application
   uses `artery_segmentation.db` inside it.
3. If neither is set, the data directory is `backend\data`.

The backend creates the data directory when the SQLAlchemy engine is imported
and creates missing tables during FastAPI startup. Schema initialization is
non-destructive: an unsupported schema version or an unversioned, non-empty
database stops startup rather than dropping or resetting records. SQLite
foreign-key checks are enabled on each application connection.

The database persists across restarts when the same `DATABASE_URL` /
`ARTERY_DATA_DIR` settings are used. The application uses one configured
database URL; changing that setting can point a later run to a different file.
No second database file is created by the default code path. Avoid relative
`DATABASE_URL` paths because their location depends on the process working
directory. The read-only inspector refuses an ambiguous relative URL; pass
`--database` with the resolved file path instead.

Automated tests use temporary directories and do not initialize or reset the
normal workspace database. Do not copy production data into a test directory.

Image bytes and analysis artifacts are files, not SQLite BLOBs:

- `backend\data\uploads\<user-id>\<case-id>\...`
- `backend\data\results\<user-id>\<case-id>\<analysis-id>\...`

Back up the database and both file trees together.

### Tables and columns

The schema currently has nine application tables. `JSON` columns are represented
by SQLite JSON-compatible text. Column names below match the SQLAlchemy models.

#### `schema_versions`

Tracks the application schema version.

| Column       | Type               | Purpose                               |
| ------------ | ------------------ | ------------------------------------- |
| `id`         | INTEGER, PK        | Version row key; current row uses `1` |
| `version`    | INTEGER, required  | Applied schema version                |
| `applied_at` | DATETIME, required | Version-record timestamp              |

#### `users`

Local accounts. Do not expose `hashed_password` in ordinary queries or exports.

| Column            | Type                                 | Purpose                         |
| ----------------- | ------------------------------------ | ------------------------------- |
| `id`              | VARCHAR(36), PK                      | User identifier                 |
| `name`            | VARCHAR(100), required               | Account display name            |
| `email`           | VARCHAR(254), required, unique index | Normalized account email        |
| `hashed_password` | VARCHAR(255), required               | One-way password hash           |
| `is_active`       | BOOLEAN, required                    | Account state                   |
| `token_version`   | INTEGER, required                    | Access-token revocation version |
| `created_at`      | DATETIME, required                   | Creation time                   |
| `updated_at`      | DATETIME, required                   | Last update time                |

#### `refresh_tokens`

Refresh-token revocation/expiry records. Only a one-way token hash is stored.

| Column       | Type                                    | Purpose               |
| ------------ | --------------------------------------- | --------------------- |
| `id`         | INTEGER, PK                             | Record identifier     |
| `user_id`    | VARCHAR(36), FK -> `users.id`, required | Account owner         |
| `token_hash` | VARCHAR(64), required, unique           | Hash of refresh token |
| `expires_at` | DATETIME, required                      | Expiry time           |
| `revoked`    | BOOLEAN, required                       | Revocation status     |
| `created_at` | DATETIME, required                      | Record creation time  |

#### `cases`

User-owned case metadata.

| Column             | Type                                    | Purpose                |
| ------------------ | --------------------------------------- | ---------------------- |
| `id`               | INTEGER, PK                             | Numeric case ID        |
| `user_id`          | VARCHAR(36), FK -> `users.id`, required | Case owner             |
| `case_name`        | VARCHAR(150), required                  | Case label             |
| `target_vessel`    | VARCHAR(100), nullable                  | Recorded target vessel |
| `imaging_modality` | VARCHAR(50), nullable                   | Recorded modality      |
| `status`           | VARCHAR(30), required                   | Case workflow status   |
| `description`      | TEXT, nullable                          | Case description       |
| `notes`            | TEXT, nullable                          | Research notes         |
| `created_at`       | DATETIME, required                      | Creation time          |
| `updated_at`       | DATETIME, required                      | Last update time       |

#### `uploaded_images`

Image metadata; image content is stored below `data\uploads`.

| Column              | Type                                | Purpose                     |
| ------------------- | ----------------------------------- | --------------------------- |
| `id`                | INTEGER, PK                         | Numeric image ID            |
| `case_id`           | INTEGER, FK -> `cases.id`, required | Parent case                 |
| `original_filename` | VARCHAR(255), required              | Sanitized uploaded filename |
| `stored_filename`   | VARCHAR(255), required, unique      | Generated local filename    |
| `storage_path`      | VARCHAR(500), required, unique      | Data-root-relative path     |
| `file_format`       | VARCHAR(10), required               | `png` or `jpeg`             |
| `width`             | INTEGER, required                   | Stored image width          |
| `height`            | INTEGER, required                   | Stored image height         |
| `file_size`         | INTEGER, required                   | Stored bytes                |
| `uploaded_at`       | DATETIME, required                  | Upload time                 |

#### `analyses`

One record per model run. `result_summary` stores the saved presentation
structure and artifact-path map for that analysis.

| Column            | Type                                          | Purpose                                    |
| ----------------- | --------------------------------------------- | ------------------------------------------ |
| `id`              | INTEGER, PK                                   | Numeric analysis ID                        |
| `case_id`         | INTEGER, FK -> `cases.id`, required           | Parent case                                |
| `image_id`        | INTEGER, FK -> `uploaded_images.id`, required | Input scan                                 |
| `model_name`      | VARCHAR(100), required                        | Selected model/workflow                    |
| `analysis_status` | VARCHAR(30), required                         | Processing/completed/failed                |
| `started_at`      | DATETIME, required                            | Start time                                 |
| `completed_at`    | DATETIME, nullable                            | Completion/failure time                    |
| `error_message`   | TEXT, nullable                                | Internal failure detail                    |
| `result_summary`  | JSON, nullable                                | Persisted analysis and artifact references |
| `created_at`      | DATETIME, required                            | Record creation time                       |

#### `segmentation_results`

Normalized segmentation metadata and relative artifact paths.

| Column                   | Type                                   | Purpose                        |
| ------------------------ | -------------------------------------- | ------------------------------ |
| `id`                     | INTEGER, PK                            | Record identifier              |
| `analysis_id`            | INTEGER, FK -> `analyses.id`, required | Parent analysis                |
| `model_name`             | VARCHAR(100), required                 | Segmentation model             |
| `mask_path`              | VARCHAR(500), required                 | Saved mask path                |
| `probability_map_path`   | VARCHAR(500), nullable                 | Saved probability-map path     |
| `original_image_path`    | VARCHAR(500), required                 | Input image path               |
| `foreground_pixel_count` | INTEGER, required                      | Saved foreground count         |
| `image_width`            | INTEGER, required                      | Inference width                |
| `image_height`           | INTEGER, required                      | Inference height               |
| `metadata`               | JSON, nullable                         | Threshold and overlay metadata |
| `created_at`             | DATETIME, required                     | Result creation time           |

#### `geometry_results`

Normalized centerline, branch-diameter, and geometry metadata for an analysis.

| Column                   | Type                                   | Purpose                             |
| ------------------------ | -------------------------------------- | ----------------------------------- |
| `id`                     | INTEGER, PK                            | Record identifier                   |
| `analysis_id`            | INTEGER, FK -> `analyses.id`, required | Parent analysis                     |
| `centerline_path`        | VARCHAR(500), nullable                 | Saved centerline path               |
| `branch_count`           | INTEGER, required                      | Saved branch count                  |
| `centerline_pixel_count` | INTEGER, required                      | Saved centerline pixels             |
| `diameter_measurements`  | JSON, nullable                         | Saved branch/diameter values        |
| `geometry_metadata`      | JSON, nullable                         | Method and post-processing metadata |
| `measurement_unit`       | VARCHAR(30), required                  | Current pipeline uses pixels        |
| `created_at`             | DATETIME, required                     | Result creation time                |

#### `stenosis_results`

Normalized experimental narrowing estimates and classifications.

| Column                              | Type                                   | Purpose                              |
| ----------------------------------- | -------------------------------------- | ------------------------------------ |
| `id`                                | INTEGER, PK                            | Record identifier                    |
| `analysis_id`                       | INTEGER, FK -> `analyses.id`, required | Parent analysis                      |
| `branch_identifier`                 | VARCHAR(100), required                 | Branch label                         |
| `stenosis_percentage`               | FLOAT, required                        | Persisted estimate, not recalculated |
| `severity_classification`           | VARCHAR(30), required                  | Persisted provisional class          |
| `classification_threshold_metadata` | JSON, nullable                         | Saved classification parameters      |
| `is_clinically_validated`           | BOOLEAN, required                      | Current pipeline stores false        |
| `measurement_unit`                  | VARCHAR(30), required                  | Current pipeline uses pixels         |
| `created_at`                        | DATETIME, required                     | Result creation time                 |

### Keys, indexes, and delete behavior

- `users.email` has a unique index.
- `cases` is indexed by `(user_id, created_at)`.
- Image rows are indexed by `(case_id, uploaded_at)`.
- Analysis rows are indexed by `(case_id, created_at)` and `image_id`.
- Result rows are indexed by `analysis_id`; refresh tokens by `(user_id, expires_at)`.
- `users.email` must contain more than three characters; application-level
  registration also validates and normalizes its format.
- `cases.case_name` must contain 1-150 characters.
- `uploaded_images.file_size` must be non-negative and image width/height must
  be positive.
- Cases reference users; images and analyses reference cases; analyses also
  reference input images; all normalized result records reference analyses.
- Foreign keys use `ON DELETE CASCADE` where declared. User/case ORM
  relationships also cascade owned rows.
- Deleting a case through the application removes its database children and
  then its associated upload/result directories. That operation is destructive;
  it is not part of inspection or backup.

### Read-only inspection utility

From the repository root:

```powershell
.\.venv\Scripts\python.exe backend\inspect_database.py
```

The utility lists tables, columns, foreign keys, record counts, cases/owner
names, image metadata, and analyses. It opens SQLite in read-only mode and
never selects password hashes, refresh-token hashes, or token values. It refuses
to create a missing database. To inspect a separate backup:

```powershell
.\.venv\Scripts\python.exe backend\inspect_database.py --database "D:\Backups\artery_segmentation.db"
```

### Open with DB Browser for SQLite

1. Install DB Browser for SQLite from its official distribution.
2. Stop the backend before direct inspection or any edits.
3. Open `backend\data\artery_segmentation.db` with **Open Database**.
4. Use **Database Structure** for table columns and indexes.
5. Use **Browse Data** and select `cases`, `uploaded_images`, `analyses`,
   `segmentation_results`, `geometry_results`, or `stenosis_results`.
6. Join `cases.user_id` to `users.id`; do not browse/export
   `users.hashed_password` or the `refresh_tokens` table unless doing controlled
   security maintenance.
7. Prefer not to edit production records manually. The application does not
   provide a public database-administration UI.

### Safe SQL examples

Run read-only `SELECT` queries in DB Browser. Do not run `DELETE`, `DROP`,
`UPDATE`, or schema-changing statements against the working database.

```sql
SELECT id, case_name, user_id, status, created_at
FROM cases
ORDER BY created_at DESC;

SELECT c.id AS case_id, c.case_name, u.name AS owner_name, c.status
FROM cases AS c
JOIN users AS u ON u.id = c.user_id
ORDER BY c.created_at DESC;

SELECT i.id AS image_id, i.case_id, i.original_filename, i.width, i.height,
       i.file_size, i.uploaded_at
FROM uploaded_images AS i
ORDER BY i.uploaded_at DESC;

SELECT a.id AS analysis_id, a.case_id, a.image_id, a.model_name,
       a.analysis_status, a.started_at, a.completed_at
FROM analyses AS a
ORDER BY a.created_at DESC;

PRAGMA foreign_key_check;
```

Avoid selecting `hashed_password`, `token_hash`, and full `result_summary` for
ordinary inspection. `result_summary` can contain detailed saved analysis
metadata and local artifact paths.

### Export a table to CSV

In DB Browser, stop backend writes, select the table under **Browse Data**, and
use **File -> Export -> Table(s) as CSV file**. Export only the fields needed;
exclude credential columns. CSV files can contain case information, so store
and share them securely.

### Backup and restore safely

The consistent backup includes the SQLite database plus `uploads` and
`results` from the same data directory. Prefer a stopped backend for a simple
file copy:

```powershell
$backup = Join-Path $PWD ("backup-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
New-Item -ItemType Directory -Path $backup | Out-Null
Copy-Item backend\data\artery_segmentation.db $backup
Copy-Item backend\data\uploads (Join-Path $backup "uploads") -Recurse
Copy-Item backend\data\results (Join-Path $backup "results") -Recurse
```

If the backend must remain online, use SQLite's backup API for the database
file and copy the image/result trees in a coordinated maintenance window. A
plain copy of an actively written SQLite file may not be a consistent backup.

To validate a backup, restore it into a **separate** data directory; do not
overwrite `backend\data`:

```powershell
$restoreDir = Join-Path $PWD "backend\data-restore-check"
New-Item -ItemType Directory -Force -Path $restoreDir | Out-Null
Copy-Item "D:\Backups\artery_segmentation.db" $restoreDir
Copy-Item "D:\Backups\uploads" $restoreDir -Recurse
Copy-Item "D:\Backups\results" $restoreDir -Recurse
.\.venv\Scripts\python.exe backend\inspect_database.py `
  --database (Join-Path $restoreDir "artery_segmentation.db")
```

Inspect the restored records and verify that upload/artifact paths exist before
pointing the app at that restored directory. Keep the original data untouched
until restore validation is complete.

---

<a id="doc-pdf-report-guide-md"></a>

## PDF_REPORT_GUIDE.md

## PDF Report Guide

### Generate and download

1. Sign in and open **Case History**.
2. Open the required case's **Case Details** page.
3. In **Analysis for PDF report**, select the exact saved analysis ID, model,
   and status.
4. Select **Download PDF Report**. The browser downloads
   `arteryai_case_<case-id>_analysis_<analysis-id>_report.pdf`.
5. If the request fails, Case Details displays the backend error; no success
   state is shown before a successful PDF response.

The current result panels continue to show the case's latest analysis. The
report selector is independent and sends the selected analysis ID, so a report
for an earlier run does not combine it with the latest run.

### API and data source

Authenticated endpoint:

```text
GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf
```

The API verifies that the signed-in user owns the case and that the selected
analysis belongs to that case. The generator reads that analysis's persisted
case, scan metadata, result rows, saved `result_summary`, and artifact map.
Geometry and stenosis values are displayed as saved; they are not recomputed
when generating a PDF.

The PDF contains the application/report header, generation timestamp, case and
analysis IDs, stored case and scan metadata, model/status/timestamps,
segmentation counts and dimensions, saved geometry/diameter values, saved
stenosis estimates/classifications, available real image artifacts, and an
experimental/non-clinical disclaimer. Password data and refresh tokens are not
included.

### Missing artifacts and limitations

The original scan and linked artifacts are embedded only when the referenced
file exists inside the configured application data directory and is a readable
image. Missing, invalid, oversized, or path-escaping artifacts are omitted with
an explanatory note in the report. Other persisted sections can still be
reported. The generator never searches arbitrary filesystem locations.

The report includes only fields already persisted for the selected analysis.
Unavailable values are left out or shown as not recorded; no predictions,
measurements, patient identifiers, or clinical conclusions are invented.
Geometry/stenosis measurements are experimental pixel-based values and are not
clinically validated. This is not a medical diagnosis.

The backend requires the `reportlab` dependency, included in
`backend\requirements.txt`; install/update with:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

---

<a id="doc-frontend-readme-md"></a>

## frontend/README.md

ArteryAI – Frontend

1. Project Overview

ArteryAI is the frontend application for Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques. It provides a user-friendly interface for uploading angiography images, managing cases, viewing processing status, and visualizing segmentation results when available.

The frontend is designed to integrate with a backend API that handles image processing and deep learning model inference.

2. Features

- Dashboard: Displays an overview of cases and project activity.
- Case Management: View and organize patient imaging cases using the available case information.
- Image Upload: Provides an interface for selecting angiography images for processing.
- Processing Status: Displays the available status of image-processing tasks.
- Segmentation Results: Provides a UI for viewing segmentation outputs when available.
- A mock-case data module and mock-mode flag exist in the source, but the
  current API service flow does not consume them.
- Responsive UI: Designed to work across different screen sizes.
- Reusable Components: Uses reusable UI components to maintain consistency across pages.

3. Technology Stack

- React – Building the user interface
- Vite – Development server and build tool
- Tailwind CSS – Styling and responsive layouts
- React Router – Client-side navigation
- Axios – HTTP requests to backend APIs
- Lucide React – Icons
- JavaScript – Frontend programming language

4. Project Structure

frontend/
├── public/
├── src/
│ ├── components/ # Reusable UI components
│ ├── pages/ # Application pages
│ ├── services/ # API and application services
│ ├── contexts/ # Shared application state
│ ├── mocks/ # Sample data for demo mode
│ ├── App.jsx # Main application component
│ └── main.jsx # Application entry point
├── .env.example # Example environment configuration
├── index.html
├── package.json
├── vite.config.js
└── README.md

The structure above is illustrative. Keep only folders and files that exist in your project.

5. Prerequisites

Install the following before running the application:

- Node.js (a version compatible with the project dependencies)
- npm
- Git

6. Installation

Navigate to the frontend directory:

cd frontend

Install dependencies:

npm install

7. Environment Configuration

Create a local `.env.local` file based on `.env.example` when the example values
need to be changed.

Example configuration:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
VITE_BACKEND_URL=http://127.0.0.1:8000
VITE_USE_MOCK=false
VITE_SUPPORTED_IMAGE_FORMATS=.png,.jpg,.jpeg
VITE_MAX_UPLOAD_SIZE_MB=25
```

The backend signing secret must never be placed in frontend environment variables.

8. Run the Application

Start the Vite development server:

npm run dev

Open the local URL printed in your terminal, usually:

http://localhost:5173

9. Mock and Demo Mode

`VITE_USE_MOCK` is present as a configuration flag, but no current service
uses the exported mock-mode value and `mockCases.js` is not wired into the
active account/case/analysis flow. Keep it false. Local workflows use the
backend API, and the application does not substitute sample predictions when
a model or checkpoint is unavailable.

10. Backend Integration

The frontend communicates with the local FastAPI backend for authentication,
case management, image uploads, persisted analyses, and protected artifacts.
See the repository-root `README.md` for the local startup instructions.

11. Build the Application

To create a production build:

npm run build

To preview the production build locally, if the preview script is configured:

npm run preview

12. Development Notes

- Keep components reusable and maintain a consistent UI.
- Use responsive layouts and accessible form controls.
- Validate image file types and sizes before upload.
- Handle API errors and loading states clearly.
- Keep mock data separate from actual backend responses.
- Do not display mock segmentation results as real medical findings.
- Test changes before pushing them to the shared repository.

13. Project Status

The frontend is part of the local ArteryAI research/demo application. See the
repository-root `README.md` and `TESTING_AND_VALIDATION.md` for current
implementation status and verification evidence.

This frontend is intended for project development and demonstration. Its interface does not independently provide a clinically validated diagnosis.

⸻

Project: ArteryAI – Artery Segmentation and Stenosis Detection
Module: Frontend
Framework: React + Vite
Styling: Tailwind CSS

---
