# Database Documentation

## Technology and locations

The local backend uses SQLAlchemy with SQLite. The default database is
`backend\data\artery_segmentation.db`. `ARTERY_DATA_DIR` changes the default
data root; a non-empty `DATABASE_URL` selects the SQLite database file.
Uploads and result artifacts remain under `ARTERY_DATA_DIR` in `uploads` and
`results`.

Avoid setting `DATABASE_URL` to a path inside a source directory. Keep the
database, uploads, and results together and excluded from Git. The application
does not encrypt SQLite or image files at rest.

## Tables and relationships

The current version-1 schema has nine tables:

| Table | Purpose and key relationship |
|---|---|
| `schema_versions` | Current schema version and application time |
| `users` | Account profile, unique normalized email, password hash, active state, token version |
| `refresh_tokens` | Hashed refresh-token value, user FK, expiry and revocation state |
| `cases` | User-owned case metadata; numeric integer primary key |
| `uploaded_images` | Case-owned image metadata; file bytes live on disk |
| `analyses` | Case/image relationship, model name, status, timestamps, error, JSON presentation/artifact map |
| `segmentation_results` | Per-analysis model mask/probability paths, dimensions, foreground count, metadata |
| `geometry_results` | Per-analysis centerline path, branch counts, pixel diameters, metadata |
| `stenosis_results` | Per-analysis branch narrowing estimate, provisional label, validation flag, units |

Relationships: a user owns many cases and refresh tokens; a case has images
and analyses; an analysis references one input image and can have segmentation,
geometry, and stenosis rows. Foreign keys and ORM relationships cascade child
records on deletion. `users.email` is uniquely indexed. Cases, images,
analyses, and result records have lookup indexes.

There is no separate patient table, model registry, or role table. The user
profile ID is a string; case/image/analysis IDs are integer values.

## Password and token storage

Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes with 600,000
iterations. Refresh tokens are stored as SHA-256 hashes. Access tokens are
signed with a backend-only HS256 secret. Never include a real `.env` file or
database in documentation, logs, or Git.

## Initialization and schema changes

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

## File persistence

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

## Safe backup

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

## Safe restore drill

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

## Deletion and retention

Deleting a case through the API cascades its database rows and removes its
upload/result directories. It is destructive. If filesystem cleanup fails
after the database commit, orphaned files can remain. No automatic retention
or archival policy is configured.
