# PDF Report Guide

## Generate and download

1. Sign in and open **Case History**.
2. Open the required case's **Case Details** page.
3. In **Analysis for PDF report**, select the exact saved analysis ID, model,
   and status.
4. Select **Download PDF Report**. The browser downloads
   `arteryai_case_<case-id>_analysis_<analysis-id>_report.pdf`.
5. If the request fails, Case Details displays the backend error; no success
   state is shown before a successful PDF response.

The current result panels continue to show the case's latest analysis. The
report selector is independent and sends the selected analysis ID, so a report
for an earlier run does not combine it with the latest run.

## API and data source

Authenticated endpoint:

```text
GET /api/v1/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf
```

The API verifies that the signed-in user owns the case and that the selected
analysis belongs to that case. The generator reads that analysis's persisted
case, scan metadata, result rows, saved `result_summary`, and artifact map.
Geometry and stenosis values are displayed as saved; they are not recomputed
when generating a PDF.

The PDF contains the application/report header, generation timestamp, case and
analysis IDs, stored case and scan metadata, model/status/timestamps,
segmentation counts and dimensions, saved geometry/diameter values, saved
stenosis estimates/classifications, available real image artifacts, and an
experimental/non-clinical disclaimer. Password data and refresh tokens are not
included.

## Missing artifacts and limitations

The original scan and linked artifacts are embedded only when the referenced
file exists inside the configured application data directory and is a readable
image. Missing, invalid, oversized, or path-escaping artifacts are omitted with
an explanatory note in the report. Other persisted sections can still be
reported. The generator never searches arbitrary filesystem locations.

The report includes only fields already persisted for the selected analysis.
Unavailable values are left out or shown as not recorded; no predictions,
measurements, patient identifiers, or clinical conclusions are invented.
Geometry/stenosis measurements are experimental pixel-based values and are not
clinically validated. This is not a medical diagnosis.

The backend requires the `reportlab` dependency, included in
`backend\requirements.txt`; install/update with:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```
