# Windows Deployment and Local Run Guide

## Supported local setup

- Windows 10/11 and PowerShell.
- Python 3.10 or later.
- Node.js 20.19+ or 22.12+ and npm (Vite 8 requirement).
- Existing runtime files:
  - `backend\results\unet_syntax_improved.pth`
  - `backend\results\attention_unet_stenosis_v4.pth`

The Python requirements are not version-pinned. `requirements-dev.txt` adds
`pytest` and `httpx` to the backend requirements. The frontend uses
`package-lock.json`; `npm ci` installs the locked Node dependency tree.

## Install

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

## Environment configuration

`backend\.env.example` is a template. The standard launcher uses
`backend\.env`; it creates a random JWT secret there if no secret is configured
and preserves it across restarts. Do not display, copy, or commit the secret.

| Backend setting | Purpose |
|---|---|
| `DATABASE_URL` | Optional SQLite URL; leave empty to use the database below `ARTERY_DATA_DIR` |
| `ARTERY_DATA_DIR` | Optional root for SQLite, uploads, and results; default `backend\data` |
| `JWT_SECRET_KEY` | Backend-only signing key; minimum 32 characters |
| `ACCESS_TOKEN_MINUTES` | Access-token expiry; default 15 |
| `REFRESH_TOKEN_DAYS` | Refresh-token expiry; default 30 |
| `MAX_UPLOAD_BYTES` | Upload byte limit; default 26,214,400 (25 MiB) |
| `FRONTEND_ORIGINS` | Comma-separated allowed browser origins |

`frontend\.env.example` documents:

- `VITE_API_BASE_URL`, normally `http://127.0.0.1:8000/api/v1`.
- `VITE_BACKEND_URL`, normally `http://127.0.0.1:8000`.
- Supported image extensions and the upload-size UI setting.

Copy it to `frontend\.env.local` only for machine-specific overrides. Never
put JWT or database credentials in any `VITE_*` setting; Vite variables are
bundled into browser-visible code. Restart Vite after changing its environment.

## Start services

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

## Shutdown

Press Ctrl+C in the frontend terminal, wait for the PowerShell prompt, then
press Ctrl+C in the backend terminal and wait for its prompt. Do not kill
processes by name; the application runs in the foreground. The backend
launcher does not create a service or PID file.

## Database and storage

Default locations:

```text
backend\data\artery_segmentation.db
backend\data\uploads\
backend\data\results\
```

Startup creates missing tables but does not reset records. Unsupported or
unversioned non-empty schemas stop startup. Back up the database and both
artifact folders together. See [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md).

## Optional LAN access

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

## Troubleshooting

| Symptom | Check |
|---|---|
| Backend refuses to start due to secret | Allow the launcher to create the ignored backend `.env`, or set a private random secret of at least 32 characters |
| Port already in use | Identify the owning process and select an available port; update the frontend API URL consistently |
| 503 during inference | Verify the correct checkpoint exists at the exact `backend\results` path and loads |
| 503 readiness | Check SQLite path/permissions; readiness checks database access only |
| 422 model selection | Use exactly `syntax`, `stenosis`, or `combined` |
| 400 upload | Check that the file is a decodable PNG/JPEG and its extension matches its content |
| Inference fails for dimensions | Current model path does not pad/resize before skip connections; compatible image dimensions are required |
| Browser CORS/network error | Verify backend is running, frontend URL matches `FRONTEND_ORIGINS`, and Vite points to the local API |
| Database schema error | Back up the data and request an explicit migration; do not delete the database to bypass the guard |
| Missing saved artifact | Check the selected analysis ID and whether the file exists under that analysis directory |

More detail is in [API_DOCUMENTATION.md](./API_DOCUMENTATION.md),
[DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md), and
[TESTING_AND_VALIDATION.md](./TESTING_AND_VALIDATION.md).
