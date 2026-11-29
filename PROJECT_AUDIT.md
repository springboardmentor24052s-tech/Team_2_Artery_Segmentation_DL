# Project Feature Audit and Implementation Plan

## Scope and evidence

This audit reflects the current repository and its local validation evidence.
It distinguishes source-code presence from verified runtime behavior. The
working tree already contained local authentication, persistence, case, and ML
changes before this audit; those changes are preserved. The dashboard summary,
persisted theme switch, and expanded selected-analysis PDF described below have
since been implemented and exercised locally.

| Module | Required feature | Actual implementation and evidence | Status | Required action |
|---|---|---|---|---|
| Project foundation | Existing React and FastAPI application | React/Vite routes are in `frontend/src/App.jsx`; FastAPI registers local routers in `backend/app/main.py`. | IMPLEMENTED AND VERIFIED | Keep existing stack and routes. |
| Authentication | Registration, login, refresh, logout, profile | Local JWT/token endpoints are in `backend/app/routes/auth.py` and `users.py`; frontend services persist/refresh tokens. Backend tests cover registration, login, refresh rotation, logout, password hashing, and token hashing. | IMPLEMENTED AND VERIFIED | Retain; continue owner-scoping checks. |
| Access control | Protected API and case ownership | Local case, analysis, image, and report routes use the authenticated user and ownership helpers. API tests verify one user's case is unavailable to another. | IMPLEMENTED AND VERIFIED | Keep all new aggregate queries user-scoped. |
| Patient records and roles | Patient entities, role-based access | The schema has `users` and user-owned `cases`; no patient entity or role model/API is present. | NOT IMPLEMENTED | Do not invent patient data or role behavior. |
| Case management | Create, list, retrieve, update, delete, persistence | SQLAlchemy `Case` model and `/sql/cases` CRUD routes exist. Temporary-DB tests cover CRUD, ownership, FK behavior, and preservation on reinitialization. | IMPLEMENTED AND VERIFIED | Keep destructive case deletion explicit and ownership-checked. |
| Image upload | Validate and persist supported scans | Local image routes store decoded PNG/JPG/JPEG files and metadata; configured limit is 25 MiB. | IMPLEMENTED BUT NOT FULLY VERIFIED | Continue negative upload/error testing; do not claim DICOM support. |
| Preprocessing | Model input preparation and persisted stages | `segmentation.py` loads grayscale pixels and normalizes to `[0,1]`; each new analysis saves per-analysis grayscale/normalized artifacts and preprocessing metadata. Contrast enhancement and denoising are explicitly not applied. Real API inference and protected artifact retrieval were verified. | IMPLEMENTED AND VERIFIED (API-level) | Keep historical analyses without saved stages clearly marked unavailable; do not reconstruct them. |
| DICOM and 3D | Medical DICOM metadata, volume support | Allowed formats and inference path support PNG/JPG/JPEG 2D only. | NOT IMPLEMENTED | Requires a designed, tested DICOM/3D pipeline and dependencies. |
| Syntax U-Net | Checkpoint loading, segmentation, mask and overlay persistence | Real Syntax inference completed through the authenticated API using the existing checkpoint and an existing scan, with temporary database/storage. The result and protected mask/overlay artifacts were retrieved after closing and reopening the API lifespan against the same temporary database. | IMPLEMENTED AND VERIFIED (local inference; not clinical validation) | Preserve weights; do not infer clinical accuracy from a per-image result. |
| Attention U-Net V4 | Checkpoint loading, segmentation, probability map and overlay | Real Attention U-Net V4 inference completed through the authenticated API using the existing checkpoint. Its mask, probability output, candidate extraction, and localized artifact were saved and retrieved from temporary storage. | IMPLEMENTED AND VERIFIED (local inference; not clinical validation) | Preserve weights; describe probabilities as uncalibrated model outputs. |
| Combined workflow | Run both existing models and persist separate outputs | Real combined inference completed through the authenticated API; the saved analysis contains separate Syntax and Attention outputs and remains retrievable after closing and reopening the API lifespan against the same temporary database. | IMPLEMENTED AND VERIFIED (local inference; not clinical validation) | Preserve per-analysis artifact scoping. |
| Stenosis candidates | Extract and localize model candidates | Attention U-Net V4 probability/mask output is converted to connected-component candidates and localized; values are experimental and not a separately validated detector. | EXPERIMENTAL | Label candidates and probabilities as experimental model outputs, not diagnoses or calibrated confidence. |
| Vessel geometry | Centerline, branches, diameters, persistence | Syntax U-Net supplies the vessel mask used for centerline and diameter geometry, including during stenosis-only analyses when its checkpoint is available. The Attention output remains a candidate-region mask. New analyses persist cleaned masks and centerline overlays on both the original image and cleaned Syntax mask; geometry provenance is explicit. No physical calibration is recorded. | EXPERIMENTAL; API persistence verified | Preserve pixel units; do not convert to millimetres or misattribute Attention candidates as vessel geometry. |
| Stenosis measurements | Diameter-derived percentage and severity | `stenosis_measurement.py` computes experimental pixel narrowing and `severity_classification.py` uses provisional thresholds marked not clinically validated. | EXPERIMENTAL | Reports must label the estimate and provisional category explicitly; no clinical severity chart. |
| Explainability | Grad-CAM and attention | Grad-CAM generation is implemented for Attention U-Net V4, persists heatmap/overlay, and is labelled experimental. It does not prove clinical localization. | IMPLEMENTED BUT NOT FULLY VERIFIED | Include only saved artifacts for the selected analysis and disclose limitations. |
| Training and evaluation | Training scripts, datasets, checkpoints, reproducible metrics | Numerous training/evaluation scripts and checkpoints exist. `attention_unet_v4_training.json` reports best validation Dice `0.307496...`; this differs from some previously quoted summary metrics and must not be silently conflated with test results. | IMPLEMENTED BUT NOT FULLY VERIFIED | Identify dataset, split, threshold, and aggregation before displaying metrics. Do not retrain or overwrite checkpoints. |
| PDF reporting | Selected-analysis report and artifacts | Authenticated endpoint validates case ownership and analysis association. Reports use that analysis's persisted rows and artifacts, include artery-health and candidate assessments, pixel geometry, an explicit experimental-results disclaimer, and omit unavailable measurements. Automated report tests and real Syntax-only, Attention-only, and combined reports passed using temporary storage. | IMPLEMENTED AND VERIFIED | Keep outputs explicitly non-clinical and tied to the selected analysis. |
| PDF visualization | Original and analysis-specific real artifacts | Selected-analysis PDFs embed actual available originals, masks, overlays, probability maps, centerline/localization, and Grad-CAM where saved. Real inference reports embedded images for all three modes. Preprocessed image and diameter plot are not generated by the current pipeline; native browser download saving was not independently verified. | IMPLEMENTED BUT NOT FULLY VERIFIED | Do not imply missing visualizations exist; retain exact-analysis scoping. |
| JSON/CSV exports | Persisted analysis and stenosis exports | Case Details exports persisted geometry/stenosis result data; export actions are implemented in the existing UI. | IMPLEMENTED BUT NOT FULLY VERIFIED | Keep selected case/analysis association and omit unavailable values. |
| Dashboard statistics | Actual per-user cases, scans, and all analyses | Authenticated `/api/v1/dashboard/summary` aggregates user-owned cases, image metadata, all analyses, completed outputs, candidates, and checkpoint availability. Temporary-database tests verify counts and user isolation. Browser validation registered a disposable user, created a persisted case through the UI, and confirmed the dashboard displayed one case, zero scans/analyses, and two available checkpoints. | IMPLEMENTED AND VERIFIED | Keep summary queries owner-scoped and sourced from persisted rows. |
| Dashboard charts | Activity and workflow distributions | Dashboard presents seven-day activity and workflow/status counts from persisted analysis records, including repeated runs, with empty and error states. | IMPLEMENTED AND VERIFIED | Do not present unverified model benchmark metrics as dashboard facts. |
| Model-performance dashboard | Verified benchmark metrics | UI intentionally withholds metrics pending verification; result files exist but validation and test figures need reconciliation before presentation. | IMPLEMENTED BUT NOT FULLY VERIFIED | Do not display model scores until the evaluation split and aggregation are confirmed. |
| Theme | Application-wide light/dark switch and persistence | Shared theme context/toggle applies the persisted `arteryai-theme` preference to authentication and protected screens; an early document script applies it before React renders. Browser verification confirmed the login-page toggle changed the theme and body background, and the dark preference survived a reload. | IMPLEMENTED AND VERIFIED | Retain visual contrast review on other pages as part of UI work. |
| Case History and Details | API-backed cases and selected historical analysis | Case Details now loads the selected analysis detail from the API and uses that analysis for result panels and PDF requests. Detail retrieval after reopening the API lifespan was verified; production build passed. Full visual browser verification of the updated result panels remains pending. | IMPLEMENTED; API-VERIFIED, UI-VISUAL CHECK PENDING | Do not claim browser-screen verification based on compilation alone. |
| Notifications | Persisted event notifications | No notification API, persistence model, or notification screen is registered. | NOT IMPLEMENTED | Implement only if supported by actual application events; no clinical alerts. |
| Model management | Checkpoint/version registry and comparison screen | Checkpoint files and training/evaluation artifacts exist locally; no authenticated model registry/comparison UI/API exists. | PARTIALLY IMPLEMENTED | Report only metadata actually present; avoid invented version/deployment status. |
| Database | SQLite schema, relationships, and restart-safe initialization | Nine SQLAlchemy tables, ownership/FK relationships, schema versioning, non-destructive initialization, and temporary-DB persistence tests exist. The default workspace database file was absent during the prior validation. | IMPLEMENTED BUT NOT FULLY VERIFIED | Preserve the configured database and verify the actual data directory on the user's machine. |
| Database inspection and recovery | Read-only inspection and backup/restore procedure | Read-only inspector and backup/restore instructions are documented; relative database URLs are rejected by the inspector. No full restore drill against user data was performed. | IMPLEMENTED BUT NOT FULLY VERIFIED | Keep inspection read-only; validate restores in a separate directory. |
| Local startup | Windows backend/frontend startup | The Windows backend script started successfully against an isolated temporary data directory; `GET /health` returned `{"status":"healthy"}`. Vite served the login page locally. Both listeners were stopped and temporary data removed; graceful Ctrl+C behavior was not independently tested. | IMPLEMENTED BUT NOT FULLY VERIFIED | Verify foreground Ctrl+C shutdown and dashboard rendering against a live local API. |
| Cloud integration | Deployed case API | Earlier deployed case calls returned HTTP 503; this local-only audit does not change or deploy cloud services. | BLOCKED BY MISSING DATA OR DEPENDENCY | Backend administrator must repair deployed persistence; local work remains independent. |

## Documentation audit addendum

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

See [MACHINE_LEARNING_DOCUMENTATION.md](./MACHINE_LEARNING_DOCUMENTATION.md)
for the evaluation caveats and
[TESTING_AND_VALIDATION.md](./TESTING_AND_VALIDATION.md) for the exact
verified/unverified boundary.

## Remaining verification and product gaps

1. The updated backend suite, frontend production build/lint, Python compilation, and whitespace checks passed in the latest validation; rerun them after future code changes.
2. Verify graceful Ctrl+C shutdown using the documented Windows workflow without touching any existing database.
3. Updated Case Details selected-analysis output has not been manually verified in a browser; the frontend production build and actual API data path were verified separately.
4. The native browser PDF download event was not independently verified; an HTTP PDF response does not prove a file was saved.
5. Do not claim clinical validity, millimetre measurements, DICOM/3D support, patient/role management, notifications, model registry, or reconciled benchmark performance; those are not implemented or validated.
6. Keep the deployed case-API HTTP 503 blocker separate; no cloud changes are included here.
