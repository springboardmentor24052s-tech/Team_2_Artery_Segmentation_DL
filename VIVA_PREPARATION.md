# Viva Preparation

## Project overview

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

## API, authentication, and data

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

## Models and processing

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

## Evaluation and quality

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

## Limitations and future work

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
