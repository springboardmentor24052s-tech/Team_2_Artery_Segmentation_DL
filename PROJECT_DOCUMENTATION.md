# Project Documentation

## 1. Purpose and scope

ArteryAI is a local research/demo application for managing coronary
angiography case records, running two existing segmentation checkpoints, and
reviewing saved image-derived outputs. It provides engineering tools for
visualization and experimental measurements. It is not a medical device,
diagnostic tool, or clinically validated system.

The project preserves an existing React interface and FastAPI backend. The
local application stores accounts, cases, scan metadata, analysis records, and
artifact paths in SQLite and stores image files separately under a configured
data directory.

## 2. Implemented status

| Area | Status |
|---|---|
| Local authentication, refresh, logout, and profile | Implemented; automated backend tests cover core token and password behavior |
| Case CRUD, user ownership, and dashboard summaries | Implemented and tested with temporary databases |
| PNG/JPEG upload and metadata persistence | Implemented; upload limits and decode validation are enforced |
| Syntax U-Net / Attention U-Net V4 / combined inference | Implemented; real local inference was previously verified with existing checkpoints |
| Segmentation masks, probability-map images, overlays, candidates | Implemented and saved per analysis |
| Centerline, branch diameters, narrowing estimates | Implemented as experimental pixel-based processing |
| Grad-CAM | Implemented as an experimental Attention U-Net visualization |
| Selected-analysis PDF and JSON/CSV export controls | Implemented; PDF API has been exercised; complete export-file review is not independently repeated in this documentation pass |
| DICOM/3D processing and clinical validation | Not implemented |
| Public-internet production deployment | Not configured or verified |

The detailed test evidence and metric provenance are in
[TESTING_AND_VALIDATION.md](./TESTING_AND_VALIDATION.md) and
[MACHINE_LEARNING_DOCUMENTATION.md](./MACHINE_LEARNING_DOCUMENTATION.md).

## 3. Frontend architecture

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

## 4. Backend architecture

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
[API_DOCUMENTATION.md](./API_DOCUMENTATION.md).

## 5. Authentication workflow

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

## 6. Case and scan workflow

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

## 7. Scan processing workflow

### Input preparation

The stored image is decoded by OpenCV as grayscale. Pixel values are converted
to `float32` and divided by 255, then a batch and channel dimension are added.
The current path does not apply contrast enhancement, denoising, or
pre-inference resizing/padding. Images must fit the U-Net skip-connection
dimensions; dimensions not compatible with three pooling stages can fail
during inference even though they pass upload validation.

### Model execution

- **Syntax U-Net:** one-channel vessel segmentation, threshold 0.50.
- **Attention U-Net V4:** one-channel stenosis-region segmentation/candidate
  map, threshold 0.20.
- **Combined:** runs both models on the same scan and stores both outputs.

The models run on CPU. A missing required checkpoint produces an explicit
service error; there is no success-shaped fake prediction.

### Artifacts and measurements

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

## 8. Persistence, exports, and reports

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

## 9. Error handling

The API uses HTTP errors for invalid credentials, missing/foreign records,
unsupported image formats, file/image limits, invalid model selection,
missing checkpoints, unavailable saved operations, and inference/report
failures. FastAPI request validation returns 422 responses. Analysis failures
are recorded where possible and are not returned as completed analyses.

The readiness endpoint checks SQLite connectivity only. It does not check the
model checkpoints or every artifact file. Missing image/artifact files are
reported on their retrieval routes.

## 10. Security and limitations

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
