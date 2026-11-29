# System Architecture

## 1. System boundary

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

## 2. Frontend/backend interaction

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

## 3. Active backend modules

`backend/app/main.py` registers these routers under `/api/v1`:

| Router | Responsibility |
|---|---|
| `auth` | Registration, login, refresh rotation, logout |
| `users` | Current authenticated profile |
| `cases` | User-owned case CRUD |
| `dashboard` | User-scoped persisted statistics |
| `images` | Validated image upload and protected image retrieval |
| `analyses` | Inference, analysis retrieval, artifacts, geometry result retrieval, Grad-CAM, PDF |

The active schema is available through FastAPI `/openapi.json` and Swagger UI
at `/docs`. Older route modules that are not included in `main.py` are not
runtime endpoints.

## 4. Database and artifact relationships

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

## 5. Analysis pipeline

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

## 6. Lifecycle and deployment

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
