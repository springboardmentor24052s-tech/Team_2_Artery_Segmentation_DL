# SQLite Database Guide

## Location, creation, and persistence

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

## Tables and columns

The schema currently has nine application tables. `JSON` columns are represented
by SQLite JSON-compatible text. Column names below match the SQLAlchemy models.

### `schema_versions`

Tracks the application schema version.

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER, PK | Version row key; current row uses `1` |
| `version` | INTEGER, required | Applied schema version |
| `applied_at` | DATETIME, required | Version-record timestamp |

### `users`

Local accounts. Do not expose `hashed_password` in ordinary queries or exports.

| Column | Type | Purpose |
|---|---|---|
| `id` | VARCHAR(36), PK | User identifier |
| `name` | VARCHAR(100), required | Account display name |
| `email` | VARCHAR(254), required, unique index | Normalized account email |
| `hashed_password` | VARCHAR(255), required | One-way password hash |
| `is_active` | BOOLEAN, required | Account state |
| `token_version` | INTEGER, required | Access-token revocation version |
| `created_at` | DATETIME, required | Creation time |
| `updated_at` | DATETIME, required | Last update time |

### `refresh_tokens`

Refresh-token revocation/expiry records. Only a one-way token hash is stored.

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER, PK | Record identifier |
| `user_id` | VARCHAR(36), FK -> `users.id`, required | Account owner |
| `token_hash` | VARCHAR(64), required, unique | Hash of refresh token |
| `expires_at` | DATETIME, required | Expiry time |
| `revoked` | BOOLEAN, required | Revocation status |
| `created_at` | DATETIME, required | Record creation time |

### `cases`

User-owned case metadata.

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER, PK | Numeric case ID |
| `user_id` | VARCHAR(36), FK -> `users.id`, required | Case owner |
| `case_name` | VARCHAR(150), required | Case label |
| `target_vessel` | VARCHAR(100), nullable | Recorded target vessel |
| `imaging_modality` | VARCHAR(50), nullable | Recorded modality |
| `status` | VARCHAR(30), required | Case workflow status |
| `description` | TEXT, nullable | Case description |
| `notes` | TEXT, nullable | Research notes |
| `created_at` | DATETIME, required | Creation time |
| `updated_at` | DATETIME, required | Last update time |

### `uploaded_images`

Image metadata; image content is stored below `data\uploads`.

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER, PK | Numeric image ID |
| `case_id` | INTEGER, FK -> `cases.id`, required | Parent case |
| `original_filename` | VARCHAR(255), required | Sanitized uploaded filename |
| `stored_filename` | VARCHAR(255), required, unique | Generated local filename |
| `storage_path` | VARCHAR(500), required, unique | Data-root-relative path |
| `file_format` | VARCHAR(10), required | `png` or `jpeg` |
| `width` | INTEGER, required | Stored image width |
| `height` | INTEGER, required | Stored image height |
| `file_size` | INTEGER, required | Stored bytes |
| `uploaded_at` | DATETIME, required | Upload time |

### `analyses`

One record per model run. `result_summary` stores the saved presentation
structure and artifact-path map for that analysis.

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER, PK | Numeric analysis ID |
| `case_id` | INTEGER, FK -> `cases.id`, required | Parent case |
| `image_id` | INTEGER, FK -> `uploaded_images.id`, required | Input scan |
| `model_name` | VARCHAR(100), required | Selected model/workflow |
| `analysis_status` | VARCHAR(30), required | Processing/completed/failed |
| `started_at` | DATETIME, required | Start time |
| `completed_at` | DATETIME, nullable | Completion/failure time |
| `error_message` | TEXT, nullable | Internal failure detail |
| `result_summary` | JSON, nullable | Persisted analysis and artifact references |
| `created_at` | DATETIME, required | Record creation time |

### `segmentation_results`

Normalized segmentation metadata and relative artifact paths.

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER, PK | Record identifier |
| `analysis_id` | INTEGER, FK -> `analyses.id`, required | Parent analysis |
| `model_name` | VARCHAR(100), required | Segmentation model |
| `mask_path` | VARCHAR(500), required | Saved mask path |
| `probability_map_path` | VARCHAR(500), nullable | Saved probability-map path |
| `original_image_path` | VARCHAR(500), required | Input image path |
| `foreground_pixel_count` | INTEGER, required | Saved foreground count |
| `image_width` | INTEGER, required | Inference width |
| `image_height` | INTEGER, required | Inference height |
| `metadata` | JSON, nullable | Threshold and overlay metadata |
| `created_at` | DATETIME, required | Result creation time |

### `geometry_results`

Normalized centerline, branch-diameter, and geometry metadata for an analysis.

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER, PK | Record identifier |
| `analysis_id` | INTEGER, FK -> `analyses.id`, required | Parent analysis |
| `centerline_path` | VARCHAR(500), nullable | Saved centerline path |
| `branch_count` | INTEGER, required | Saved branch count |
| `centerline_pixel_count` | INTEGER, required | Saved centerline pixels |
| `diameter_measurements` | JSON, nullable | Saved branch/diameter values |
| `geometry_metadata` | JSON, nullable | Method and post-processing metadata |
| `measurement_unit` | VARCHAR(30), required | Current pipeline uses pixels |
| `created_at` | DATETIME, required | Result creation time |

### `stenosis_results`

Normalized experimental narrowing estimates and classifications.

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER, PK | Record identifier |
| `analysis_id` | INTEGER, FK -> `analyses.id`, required | Parent analysis |
| `branch_identifier` | VARCHAR(100), required | Branch label |
| `stenosis_percentage` | FLOAT, required | Persisted estimate, not recalculated |
| `severity_classification` | VARCHAR(30), required | Persisted provisional class |
| `classification_threshold_metadata` | JSON, nullable | Saved classification parameters |
| `is_clinically_validated` | BOOLEAN, required | Current pipeline stores false |
| `measurement_unit` | VARCHAR(30), required | Current pipeline uses pixels |
| `created_at` | DATETIME, required | Result creation time |

## Keys, indexes, and delete behavior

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

## Read-only inspection utility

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

## Open with DB Browser for SQLite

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

## Safe SQL examples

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

## Export a table to CSV

In DB Browser, stop backend writes, select the table under **Browse Data**, and
use **File -> Export -> Table(s) as CSV file**. Export only the fields needed;
exclude credential columns. CSV files can contain case information, so store
and share them securely.

## Backup and restore safely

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
