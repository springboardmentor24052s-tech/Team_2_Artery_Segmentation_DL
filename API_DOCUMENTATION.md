# Local API Documentation

## Base URL and authentication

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

## Common types and errors

- User IDs are strings; case, image, and analysis IDs are numeric integers.
- Standard request validation errors are HTTP 422 with a `detail` list.
- Common application errors include 400 (invalid/empty image), 401
  (credentials/token), 404 (missing or non-owned record/artifact), 409
  (duplicate email or unavailable saved operation), 413 (upload limits), 415
  (unsupported image), 500 (database/report/inference failure), and 503
  (missing required model checkpoint or database readiness failure).
- Case ownership failures are reported as not found rather than exposing
  another user's records.

## Health

| Method and path | Auth | Behavior and response |
|---|---|---|
| `GET /` | No | `{"message":"ArteryAI local backend is running","status":"ok"}` |
| `GET /health` | No | `{"status":"healthy"}`; checks API process only |
| `GET /api/v1/health/ready` | No | `{"status":"ready","database":"connected"}` after `SELECT 1`; returns 503 when SQLite is unavailable |

Readiness does not verify model checkpoints or all stored artifact files.

## Authentication and profile

### `POST /api/v1/auth/register`

Body:

```json
{"name":"<display name>","email":"user@example.test","password":"<8-128 characters>"}
```

Email is trimmed/lowercased and validated. Name is trimmed and cannot be
blank. Success is HTTP 201 and returns:

```json
{"id":"<string>","name":"<display name>","email":"user@example.test","is_active":true,"created_at":"<ISO-8601 datetime>"}
```

Duplicate email returns 409. This route does not return tokens.

### `POST /api/v1/auth/login`

Body:

```json
{"email":"user@example.test","password":"<password>"}
```

Success is HTTP 200:

```json
{"access_token":"<redacted>","refresh_token":"<redacted>","expires_in":900,"token_type":"bearer"}
```

`expires_in` is seconds; the default access lifetime is 15 minutes. Invalid
credentials return 401.

### `POST /api/v1/auth/refresh`

Body: `{"refresh_token":"<redacted>"}`. Success returns a new
`access_token`, rotated `refresh_token`, `expires_in`, and `token_type`.
Invalid, expired, revoked, or reused refresh tokens return 401.

### `POST /api/v1/auth/logout`

Requires a valid access token. Body is optional:
`{"refresh_token":"<redacted>"}`. It revokes the user's refresh tokens,
increments the access-token version, and returns
`{"message":"Logged out successfully."}`.

### `GET /api/v1/users/me`

Requires access token. Returns the current profile fields:
`id`, `name`, `email`, `is_active`, and `created_at`.

## Cases

### `GET /api/v1/sql/cases`

Returns an array of cases owned by the authenticated user, newest first. Each
case includes `case_id`, `user_id`, `case_name`, `imaging_modality`,
`target_vessel`, `status`, `description`, `notes`, `created_at`,
`updated_at`, and `latest_analysis`.

### `POST /api/v1/sql/cases`

Body:

```json
{
  "case_name":"<required, 1-150 characters>",
  "imaging_modality":"<optional, max 50>",
  "target_vessel":"<optional, max 100>",
  "description":"<optional, max 2000>",
  "notes":"<optional, max 2000>",
  "status":"pending"
}
```

Success is HTTP 201 and returns the case representation with a numeric
`case_id`. Supported status labels include created/pending,
awaiting-upload, uploaded, processing, completed, and failed; the API
normalizes them to display values.

### `GET /api/v1/sql/cases/{case_id}`

Returns the owned case; missing and non-owned cases return 404.

### `PATCH /api/v1/sql/cases/{case_id}`

Accepts any non-empty subset of the case fields above. At least one supported
field is required. Empty case names and unsupported statuses return 422.
Returns the updated case.

### `DELETE /api/v1/sql/cases/{case_id}`

Deletes the owned case and cascaded database rows, then removes associated
local upload/result folders. This is destructive and not reversible by the
API. Success returns `{"message":"Case deleted.","case_id":<integer>}`.
If filesystem cleanup fails after the database commit, the API reports an
error and files may remain.

### `GET /api/v1/sql/cases/{case_id}/summary`

Returns the same serialized owned-case representation as the case detail
route.

## Images

### `POST /api/v1/sql/cases/{case_id}/images`

Multipart form field: `file`. Accepted decoded formats are PNG/JPEG, with a
maximum 25 MiB, 8192 pixels per dimension, and 40 million pixels. The
extension must match the decoded content. Success is HTTP 201 and returns:
`image_id`, `case_id`, original/stored filenames, relative `storage_path`,
`file_format`, `width`, `height`, `file_size`, `uploaded_at`, and `image_url`.

Invalid/corrupt content returns 400, excessive size/dimensions 413, and
unsupported content 415.

### `GET /api/v1/sql/cases/{case_id}/images`

Returns an array of image metadata for the owned case.

### `GET /api/v1/sql/cases/{case_id}/images/{image_id}`

Returns the original stored PNG or JPEG as image bytes after checking case
ownership and image association. Missing metadata or file returns 404.

## Analyses

### `POST /api/v1/sql/cases/{case_id}/analyses`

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

### `GET /api/v1/sql/cases/{case_id}/analyses`

Returns the owned case's saved analysis list, newest first. Entries include
analysis/image IDs, model name, status, start/completion times, error message,
and saved `result_summary`.

### `GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}`

Returns the selected saved analysis, its associated image metadata, status,
and persisted result summary. Both the case and analysis relationship are
ownership-checked.

### `GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/artifacts/{artifact_name}`

Returns a protected artifact file referenced by that analysis. Depending on
the extension, the media type is PNG, JSON, or generic binary. Common names
include `original`, preprocessing images, Syntax/Attention masks and overlays,
probability-map PNGs, cleaned masks, centerline overlays, localization image,
stenosis report, and optional Grad-CAM files. Only artifacts saved for that
analysis are available. Missing files/artifacts return 404.

### `POST /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/geometry/{operation}?model_type=syntax`

Returns a previously persisted geometry object; this endpoint does not rerun
geometry calculations. `operation` is `postprocessing`, `centerline`, or
`stenosis-report`. `model_type` is `syntax` or `stenosis` (default `syntax`).
Unsupported operation returns 404; an operation not stored for this analysis
returns 409.

### `POST /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/explainability/gradcam`

Requires multipart `file` (the scan to explain) and a completed saved
analysis. It generates an experimental Attention U-Net V4 Grad-CAM, stores
the heatmap/overlay under that analysis, updates its result summary, and
returns `success`, method, target layer, experimental flag, and artifact URLs.
An incomplete analysis returns 409; a missing checkpoint returns 503.

### `GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf`

Returns `application/pdf` bytes with a download filename. The case and
analysis must belong together and be owned by the caller. Report contents use
the selected analysis's persisted results; inference is not rerun.

## Dashboard

### `GET /api/v1/dashboard/summary`

Requires access token. The response is scoped to the current user and includes
counts for cases, scans, analyses, completion/failure states, segmentation,
geometry, extracted/evaluated branches, candidate totals, workflow
distribution, seven-day activity, up to five recent analyses, and checkpoint
availability. Candidate and geometry values come from saved analysis
summaries/result rows, not a global dataset benchmark.

## Unmounted route modules

`backend/app/main.py` does not register older route definitions in
`analysis.py`, `analysis_backup.py`, `geometry.py`, `explainability.py`, or
the empty `upload.py`. Do not treat their prefixes as supported API endpoints.
