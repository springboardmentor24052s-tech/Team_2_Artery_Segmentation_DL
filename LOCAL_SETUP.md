# Local Windows Setup

This guide runs the existing React frontend and FastAPI backend locally. It
does not use the Render deployment and does not reset or migrate existing data.

## Requirements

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

## Configuration and database initialization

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
See [DATABASE_GUIDE.md](./DATABASE_GUIDE.md) for access and backup procedures.

Accepted scan formats are decoded PNG/JPG/JPEG up to 25 MiB. DICOM and TIFF are
not supported by the current upload workflow.

## Start the application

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

## Stop the application

Press **Ctrl+C** in the frontend terminal, then press **Ctrl+C** in the backend
terminal. Wait for each foreground process to return to the PowerShell prompt
before closing the terminal. Do not use a process-name-wide kill command; it
could stop unrelated Python processes.

The startup script runs Uvicorn in the foreground and does not create a PID
file. A separate stop script is therefore not provided.

## Troubleshooting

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

## Local data handling

Keep the database, `uploads`, and `results` directories together when backing
up or restoring the application. Do not place the database in a temporary
directory for normal use. Model measurements and stenosis classifications are
experimental and are not clinically validated.
