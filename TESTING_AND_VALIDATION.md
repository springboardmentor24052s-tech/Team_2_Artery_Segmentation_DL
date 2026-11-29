# Testing and Validation Record

## Scope and evidence standard

This report distinguishes automated tests, API checks, prior browser
automation, and unverified behavior. A successful build proves compilation,
not that every screen or workflow works. No clinical validation is claimed.
The local user's database, uploaded scans, dataset, and result files were not
reset or overwritten during this documentation pass.

## Automated checks

| Check | Result recorded |
|---|---|
| Backend tests | 12 passed in the final documentation-pass run; includes authentication, case/persistence/ownership, dashboard, PDF, and geometry cases |
| Python compilation | Passed for application and tests in the final documentation-pass run |
| Frontend production build | Passed in the final documentation-pass run |
| Frontend lint | Exited successfully with 19 warnings and no errors in the final documentation-pass run; warnings included unused imports, hook dependency/state warnings, and fast-refresh warnings |
| `git diff --check` | Passed before staging; staged documentation is checked again as part of release preparation |
| Frontend unit/e2e test command | No frontend test script or browser test suite is configured in `frontend/package.json` |

These checks must be rerun after changes. Exact commands are listed below.

## API and database checks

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

## ML and report checks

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
documented in [MACHINE_LEARNING_DOCUMENTATION.md](./MACHINE_LEARNING_DOCUMENTATION.md).
An evaluation run was deliberately not repeated because existing evaluation
scripts write to `backend/results/` and could overwrite local result artifacts.

## Browser/UI checks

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

## Error handling and security test scope

The backend suite covers core auth and ownership behavior plus selected
database/report/geometry failures. The source validates unsupported/corrupted
image uploads and checks ownership before case-scoped reads. This record does
not claim exhaustive browser-visible error testing for every listed error.
See the endpoint-specific status behavior in
[API_DOCUMENTATION.md](./API_DOCUMENTATION.md).

Application-level security facts:

- Case, image, analysis, artifact, geometry, Grad-CAM, and PDF operations are
  authenticated and case-owner checked.
- Passwords are hashed; refresh tokens are stored as hashes.
- Local files and SQLite are not application-encrypted.
- Access/refresh tokens are in browser localStorage.
- There is no public-deployment security assessment or clinical safety review.

## Windows startup

The existing Windows startup script and local Vite workflow were exercised in
an earlier isolated temporary-data smoke test; the API and frontend served
locally and the test data directory was removed. Graceful Ctrl+C behavior was
not independently captured in that test. Use the foreground commands in
[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md); stop both processes with Ctrl+C.

## Reproducible commands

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

## Remaining verification

- Complete real browser workflow from registration through a selected analysis
  and exports on the current checkout.
- Verify downloaded JSON/CSV contents match the selected case and analysis.
- Capture actual UI screenshots only after manual review.
- Test repeated-run isolation under a dedicated automated test.
- Re-run error cases in a temporary environment and record exact responses.
- Reconcile evaluation artifacts with checkpoint hashes and scripts.
- No clinical validation or clinical accuracy claim is available.
