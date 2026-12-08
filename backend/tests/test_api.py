import os
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image


_test_data = tempfile.TemporaryDirectory()
os.environ["ARTERY_DATA_DIR"] = str(Path(_test_data.name) / "data")
os.environ["JWT_SECRET_KEY"] = "local-api-test-secret-0123456789-abcdef"

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import DATA_DIR
from app.db.models import (
    Analysis,
    GeometryResult,
    SegmentationResult,
    StenosisResult,
)
from app.db.session import SessionLocal, engine


class LocalApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_context = TestClient(app)
        cls.client = cls.client_context.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_context.__exit__(None, None, None)
        engine.dispose()
        _test_data.cleanup()

    def test_authentication_and_owned_case_crud(self):
        first_user = self.client.post(
            "/api/v1/auth/register",
            json={
                "name": "Local User",
                "email": "local.user@example.test",
                "password": "local-test-password",
            },
        )
        self.assertEqual(first_user.status_code, 201, first_user.text)

        login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "LOCAL.USER@example.test",
                "password": "local-test-password",
            },
        )
        self.assertEqual(login.status_code, 200, login.text)
        tokens = login.json()
        self.assertTrue(tokens["access_token"])
        self.assertTrue(tokens["refresh_token"])
        self.assertGreater(tokens["expires_in"], 0)
        owner_headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        created = self.client.post(
            "/api/v1/sql/cases",
            headers=owner_headers,
            json={
                "case_name": "Persistence check",
                "target_vessel": "LAD",
                "description": "Local API test",
                "notes": "Must remain owner-scoped",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        case = created.json()
        self.assertIsInstance(case["case_id"], int)
        case_id = case["case_id"]

        listed = self.client.get("/api/v1/sql/cases", headers=owner_headers)
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual([item["case_id"] for item in listed.json()], [case_id])

        updated = self.client.patch(
            f"/api/v1/sql/cases/{case_id}",
            headers=owner_headers,
            json={"notes": "Updated locally"},
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["notes"], "Updated locally")

        image_buffer = BytesIO()
        Image.new("L", (8, 8), color=0).save(image_buffer, format="PNG")
        image_upload = self.client.post(
            f"/api/v1/sql/cases/{case_id}/images",
            headers=owner_headers,
            files={
                "file": (
                    "geometry-test.png",
                    image_buffer.getvalue(),
                    "image/png",
                )
            },
        )
        self.assertEqual(image_upload.status_code, 201, image_upload.text)
        with SessionLocal() as db:
            analysis = Analysis(
                case_id=case_id,
                image_id=image_upload.json()["image_id"],
                model_name="Syntax U-Net",
                analysis_status="completed",
                result_summary={
                    "presentation": {
                        "geometryResults": {
                            "syntax": {
                                "postprocessing": {
                                    "status": "success",
                                    "statistics": {"component_count": 1},
                                }
                            }
                        }
                    }
                },
            )
            db.add(analysis)
            db.commit()
            db.refresh(analysis)
            analysis_id = analysis.id

        geometry_result = self.client.post(
            f"/api/v1/sql/cases/{case_id}/analyses/{analysis_id}/geometry/postprocessing",
            headers=owner_headers,
            params={"model_type": "syntax"},
        )
        self.assertEqual(geometry_result.status_code, 200, geometry_result.text)
        self.assertEqual(
            geometry_result.json()["statistics"]["component_count"], 1
        )

        second_user = self.client.post(
            "/api/v1/auth/register",
            json={
                "name": "Another User",
                "email": "another.user@example.test",
                "password": "another-test-password",
            },
        )
        self.assertEqual(second_user.status_code, 201, second_user.text)
        second_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "another.user@example.test",
                "password": "another-test-password",
            },
        )
        self.assertEqual(second_login.status_code, 200, second_login.text)
        other_headers = {
            "Authorization": f"Bearer {second_login.json()['access_token']}"
        }
        hidden_case = self.client.get(
            f"/api/v1/sql/cases/{case_id}",
            headers=other_headers,
        )
        self.assertEqual(hidden_case.status_code, 404, hidden_case.text)
        hidden_geometry = self.client.post(
            f"/api/v1/sql/cases/{case_id}/analyses/{analysis_id}/geometry/postprocessing",
            headers=other_headers,
            params={"model_type": "syntax"},
        )
        self.assertEqual(hidden_geometry.status_code, 404, hidden_geometry.text)

        deleted = self.client.delete(
            f"/api/v1/sql/cases/{case_id}",
            headers=owner_headers,
        )
        self.assertEqual(deleted.status_code, 200, deleted.text)
        missing_case = self.client.get(
            f"/api/v1/sql/cases/{case_id}",
            headers=owner_headers,
        )
        self.assertEqual(missing_case.status_code, 404)

        refreshed = self.client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        self.assertEqual(refreshed.status_code, 200, refreshed.text)
        new_tokens = refreshed.json()
        self.assertNotEqual(new_tokens["refresh_token"], tokens["refresh_token"])
        old_token_reuse = self.client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        self.assertEqual(old_token_reuse.status_code, 401)

        new_headers = {
            "Authorization": f"Bearer {new_tokens['access_token']}"
        }
        logout = self.client.post(
            "/api/v1/auth/logout",
            headers=new_headers,
            json={"refresh_token": new_tokens["refresh_token"]},
        )
        self.assertEqual(logout.status_code, 200, logout.text)
        after_logout = self.client.get(
            "/api/v1/users/me",
            headers=new_headers,
        )
        self.assertEqual(after_logout.status_code, 401)

    def test_analysis_pdf_uses_saved_records_and_enforces_ownership(self):
        registration = self.client.post(
            "/api/v1/auth/register",
            json={
                "name": "Report Owner",
                "email": "report.owner@example.test",
                "password": "local-test-password",
            },
        )
        self.assertEqual(registration.status_code, 201, registration.text)
        login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "report.owner@example.test",
                "password": "local-test-password",
            },
        )
        self.assertEqual(login.status_code, 200, login.text)
        owner_headers = {
            "Authorization": f"Bearer {login.json()['access_token']}"
        }
        case_response = self.client.post(
            "/api/v1/sql/cases",
            headers=owner_headers,
            json={
                "case_name": "PDF consistency fixture",
                "description": "Saved case description for the report.",
                "target_vessel": "LAD",
            },
        )
        self.assertEqual(case_response.status_code, 201, case_response.text)
        case_id = case_response.json()["case_id"]

        image_buffer = BytesIO()
        Image.new("L", (16, 12), color=32).save(image_buffer, format="PNG")
        upload = self.client.post(
            f"/api/v1/sql/cases/{case_id}/images",
            headers=owner_headers,
            files={"file": ("report-scan.png", image_buffer.getvalue(), "image/png")},
        )
        self.assertEqual(upload.status_code, 201, upload.text)
        image_id = upload.json()["image_id"]

        outside_file = DATA_DIR.parent / "pdf-path-guard.txt"
        outside_file.write_text("MUST_NOT_APPEAR_IN_PDF", encoding="utf-8")
        try:
            with SessionLocal() as db:
                analysis = Analysis(
                    case_id=case_id,
                    image_id=image_id,
                    model_name="Syntax U-Net",
                    analysis_status="completed",
                    result_summary={
                        "presentation": {
                            "modelType": "syntax",
                            "notice": "Persisted experimental research output.",
                            "candidateExtraction": {
                                "candidate_count": 1,
                                "candidates": [
                                    {
                                        "candidate_id": 7,
                                        "centroid": {"x": 4.0, "y": 5.0},
                                        "bounding_box": {
                                            "x": 2,
                                            "y": 3,
                                            "width": 4,
                                            "height": 5,
                                        },
                                        "area_pixels": 20,
                                        "mean_probability": 0.72,
                                    }
                                ],
                            },
                            "geometryResults": {
                                "syntax": {
                                    "stenosisReport": {
                                        "measurement_unit": "pixels",
                                        "branches_extracted": 1,
                                        "branches_evaluated": 1,
                                        "results": [
                                            {
                                                "branch_id": 1,
                                                "deepest_candidate": {
                                                    "x": 5,
                                                    "y": 6,
                                                    "reference_diameter_pixels": 4.0,
                                                    "minimum_diameter_pixels": 3.0,
                                                    "reference_quality": "relatively_consistent",
                                                    "severity_classification": {
                                                        "severity": "mild"
                                                    },
                                                },
                                            }
                                        ],
                                    }
                                }
                            },
                        },
                        "artifacts": {
                            "syntax-mask": "../pdf-path-guard.txt",
                            "syntax-overlay": "results/missing-overlay.png",
                        },
                    },
                )
                db.add(analysis)
                db.flush()
                analysis_id = analysis.id
                db.add(
                    SegmentationResult(
                        analysis_id=analysis_id,
                        model_name="Syntax U-Net",
                        mask_path="results/missing-mask.png",
                        probability_map_path=None,
                        original_image_path=upload.json()["storage_path"],
                        foreground_pixel_count=17,
                        image_width=16,
                        image_height=12,
                        result_metadata={"threshold": 0.5},
                    )
                )
                db.add(
                    GeometryResult(
                        analysis_id=analysis_id,
                        branch_count=1,
                        centerline_pixel_count=8,
                        diameter_measurements=[
                            {
                                "branch_id": 1,
                                "pixel_count": 8,
                                "mean_diameter_pixels": 2.5,
                                "minimum_diameter_pixels": 1.5,
                                "maximum_diameter_pixels": 3.5,
                            }
                        ],
                        measurement_unit="pixels",
                    )
                )
                db.add(
                    StenosisResult(
                        analysis_id=analysis_id,
                        branch_identifier="branch-1",
                        stenosis_percentage=18.5,
                        severity_classification="mild",
                        is_clinically_validated=False,
                        measurement_unit="pixels",
                    )
                )
                db.add(
                    Analysis(
                        case_id=case_id,
                        image_id=image_id,
                        model_name="Attention U-Net V4",
                        analysis_status="completed",
                        result_summary={
                            "presentation": {
                                "notice": "UNSELECTED_ANALYSIS_ONLY",
                            }
                        },
                    )
                )
                db.commit()

            unauthenticated = self.client.get(
                f"/api/v1/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf"
            )
            self.assertEqual(unauthenticated.status_code, 401)

            report = self.client.get(
                f"/api/v1/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf",
                headers=owner_headers,
            )
            self.assertEqual(report.status_code, 200, report.text[:500])
            self.assertEqual(report.headers["content-type"], "application/pdf")
            self.assertIn(b"%PDF-", report.content[:10])
            self.assertIn(b"PDF consistency fixture", report.content)
            self.assertIn(b"Saved case description for the report.", report.content)
            self.assertIn(b"18.5", report.content)
            self.assertIn(b"branch-1", report.content)
            self.assertIn(b"Foreground pixels", report.content)
            self.assertIn(b"Stenosis candidate assessment", report.content)
            self.assertIn(b"0.72", report.content)
            self.assertIn(
                b"Stenosis localization visualization is unavailable",
                report.content,
            )
            self.assertIn(b"unavailable or invalid", report.content)
            self.assertIn(b"Important research-use disclaimer", report.content)
            self.assertIn(b"standalone", report.content)
            self.assertIn(b"/Subtype /Image", report.content)
            self.assertNotIn(b"MUST_NOT_APPEAR_IN_PDF", report.content)
            self.assertNotIn(b"UNSELECTED_ANALYSIS_ONLY", report.content)
            self.assertIn(
                f"case_{case_id}_analysis_{analysis_id}_report.pdf",
                report.headers["content-disposition"],
            )

            second_registration = self.client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Other Report User",
                    "email": "other.report@example.test",
                    "password": "local-test-password",
                },
            )
            self.assertEqual(second_registration.status_code, 201)
            second_login = self.client.post(
                "/api/v1/auth/login",
                json={
                    "email": "other.report@example.test",
                    "password": "local-test-password",
                },
            )
            other_headers = {
                "Authorization": (
                    f"Bearer {second_login.json()['access_token']}"
                )
            }
            hidden_report = self.client.get(
                f"/api/v1/sql/cases/{case_id}/analyses/{analysis_id}/report.pdf",
                headers=other_headers,
            )
            self.assertEqual(hidden_report.status_code, 404)
            missing_analysis = self.client.get(
                f"/api/v1/sql/cases/{case_id}/analyses/999999/report.pdf",
                headers=owner_headers,
            )
            self.assertEqual(missing_analysis.status_code, 404)
        finally:
            outside_file.unlink(missing_ok=True)

    def test_dashboard_summary_aggregates_owned_persisted_analyses(self):
        registration = self.client.post(
            "/api/v1/auth/register",
            json={
                "name": "Dashboard Owner",
                "email": "dashboard.owner@example.test",
                "password": "local-test-password",
            },
        )
        self.assertEqual(registration.status_code, 201, registration.text)
        login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "dashboard.owner@example.test",
                "password": "local-test-password",
            },
        )
        self.assertEqual(login.status_code, 200, login.text)
        owner_headers = {
            "Authorization": f"Bearer {login.json()['access_token']}"
        }

        def create_case_with_image(case_name):
            case_response = self.client.post(
                "/api/v1/sql/cases",
                headers=owner_headers,
                json={"case_name": case_name},
            )
            self.assertEqual(case_response.status_code, 201, case_response.text)
            image_buffer = BytesIO()
            Image.new("L", (8, 8), color=32).save(image_buffer, format="PNG")
            upload_response = self.client.post(
                f"/api/v1/sql/cases/{case_response.json()['case_id']}/images",
                headers=owner_headers,
                files={
                    "file": (
                        f"{case_name}.png",
                        image_buffer.getvalue(),
                        "image/png",
                    )
                },
            )
            self.assertEqual(upload_response.status_code, 201, upload_response.text)
            return case_response.json()["case_id"], upload_response.json()["image_id"]

        candidate_case_id, candidate_image_id = create_case_with_image(
            "Candidate case"
        )
        no_candidate_case_id, no_candidate_image_id = create_case_with_image(
            "No candidate case"
        )
        with SessionLocal() as db:
            db.add_all(
                [
                    Analysis(
                        case_id=candidate_case_id,
                        image_id=candidate_image_id,
                        model_name="Syntax U-Net",
                        analysis_status="completed",
                        result_summary={"presentation": {"modelType": "syntax"}},
                    ),
                    Analysis(
                        case_id=candidate_case_id,
                        image_id=candidate_image_id,
                        model_name="Attention U-Net V4",
                        analysis_status="completed",
                        result_summary={
                            "presentation": {
                                "modelType": "stenosis",
                                "localization": {"candidate_count": 0},
                            }
                        },
                    ),
                    Analysis(
                        case_id=candidate_case_id,
                        image_id=candidate_image_id,
                        model_name="Syntax U-Net + Attention U-Net V4",
                        analysis_status="completed",
                        result_summary={
                            "presentation": {
                                "modelType": "combined",
                                "localization": {"candidate_count": 2},
                            }
                        },
                    ),
                    Analysis(
                        case_id=no_candidate_case_id,
                        image_id=no_candidate_image_id,
                        model_name="Attention U-Net V4",
                        analysis_status="completed",
                        result_summary={
                            "presentation": {
                                "modelType": "stenosis",
                                "localization": {"candidate_count": 0},
                            }
                        },
                    ),
                    Analysis(
                        case_id=no_candidate_case_id,
                        image_id=no_candidate_image_id,
                        model_name="Syntax U-Net",
                        analysis_status="failed",
                    ),
                ]
            )
            db.commit()

        summary = self.client.get(
            "/api/v1/dashboard/summary",
            headers=owner_headers,
        )
        self.assertEqual(summary.status_code, 200, summary.text)
        data = summary.json()
        self.assertEqual(data["total_cases"], 2)
        self.assertEqual(data["total_scans"], 2)
        self.assertEqual(data["total_analyses"], 5)
        self.assertEqual(data["completed_analyses"], 4)
        self.assertEqual(data["failed_analyses"], 1)
        self.assertEqual(
            data["workflow_distribution"],
            {"syntax": 2, "stenosis": 2, "combined": 1, "other": 0},
        )
        self.assertEqual(data["candidate_summary"]["candidate_total"], 2)
        self.assertEqual(
            data["candidate_summary"]["valid_detection_analyses"], 3
        )
        self.assertEqual(
            data["candidate_summary"]["cases_with_candidates"], 1
        )
        self.assertEqual(
            data["candidate_summary"]["cases_without_candidates"], 1
        )
        self.assertEqual(len(data["activity_by_day"]), 7)
        self.assertEqual(len(data["recent_analyses"]), 5)

        second_registration = self.client.post(
            "/api/v1/auth/register",
            json={
                "name": "Dashboard Other",
                "email": "dashboard.other@example.test",
                "password": "local-test-password",
            },
        )
        self.assertEqual(second_registration.status_code, 201)
        second_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "dashboard.other@example.test",
                "password": "local-test-password",
            },
        )
        other_headers = {
            "Authorization": (
                f"Bearer {second_login.json()['access_token']}"
            )
        }
        other_summary = self.client.get(
            "/api/v1/dashboard/summary",
            headers=other_headers,
        )
        self.assertEqual(other_summary.status_code, 200, other_summary.text)
        self.assertEqual(other_summary.json()["total_cases"], 0)
        self.assertEqual(other_summary.json()["total_analyses"], 0)
        self.assertEqual(
            other_summary.json()["candidate_summary"]["candidate_total"], 0
        )


if __name__ == "__main__":
    unittest.main()
