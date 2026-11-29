import tempfile
import unittest
from pathlib import Path

from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.init import DATABASE_SCHEMA_VERSION, initialize_database
from app.db.models import (
    Analysis,
    Case,
    GeometryResult,
    RefreshToken,
    SchemaVersion,
    SegmentationResult,
    StenosisResult,
    UploadedImage,
    User,
)
from app.db.session import create_database_engine


class LocalDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "artery_test.db"
        self.engine = create_database_engine(f"sqlite:///{database_path.as_posix()}")
        initialize_database(self.engine)
        self.session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            expire_on_commit=False,
        )

    def tearDown(self):
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_initialization_creates_expected_tables_and_version(self):
        tables = set(inspect(self.engine).get_table_names())
        self.assertTrue(
            {
                "users",
                "cases",
                "uploaded_images",
                "analyses",
                "segmentation_results",
                "geometry_results",
                "stenosis_results",
                "refresh_tokens",
                "schema_versions",
            }.issubset(tables)
        )
        with self.session_factory() as session:
            version = session.scalar(select(SchemaVersion.version))
        self.assertEqual(version, DATABASE_SCHEMA_VERSION)

    def test_user_case_image_and_analysis_results_persist_after_reopen(self):
        with self.session_factory() as session:
            user = User(
                id="user-test",
                name="Local Test",
                email="local@example.test",
                hashed_password="test-hash",
            )
            case = Case(user=user, case_name="Persistent Case", status="Created")
            image = UploadedImage(
                case=case,
                original_filename="angiogram.png",
                stored_filename="stored.png",
                storage_path="uploads/user-test/1/stored.png",
                file_format="png",
                width=12,
                height=8,
                file_size=42,
            )
            analysis = Analysis(
                case=case,
                image=image,
                model_name="Syntax U-Net",
                analysis_status="completed",
                result_summary={"foreground_pixels": 9},
            )
            analysis.segmentation_results.append(
                SegmentationResult(
                    model_name="Syntax U-Net",
                    mask_path="results/user-test/1/1/syntax_mask.png",
                    original_image_path="uploads/user-test/1/stored.png",
                    foreground_pixel_count=9,
                    image_width=12,
                    image_height=8,
                    result_metadata={"model_version": "existing-checkpoint"},
                )
            )
            analysis.geometry_results.append(
                GeometryResult(
                    centerline_path="results/user-test/1/1/centerline.png",
                    branch_count=2,
                    centerline_pixel_count=10,
                    diameter_measurements=[{"branch_id": 1, "mean": 2.5}],
                    geometry_metadata={"experimental": True},
                    measurement_unit="pixels",
                )
            )
            analysis.stenosis_results.append(
                StenosisResult(
                    branch_identifier="branch-1",
                    stenosis_percentage=31.5,
                    severity_classification="mild",
                    classification_threshold_metadata={"source": "provisional"},
                    is_clinically_validated=False,
                    measurement_unit="pixels",
                )
            )
            session.add(user)
            session.commit()
            case_id = case.id
            image_id = image.id
            analysis_id = analysis.id

        self.engine.dispose()
        self.engine = create_database_engine(
            f"sqlite:///{(Path(self.temp_dir.name) / 'artery_test.db').as_posix()}"
        )
        self.session_factory.configure(bind=self.engine)

        with self.session_factory() as session:
            saved_case = session.get(Case, case_id)
            saved_image = session.get(UploadedImage, image_id)
            saved_analysis = session.get(Analysis, analysis_id)
            self.assertEqual(saved_case.case_name, "Persistent Case")
            self.assertEqual(saved_image.file_size, 42)
            self.assertEqual(saved_analysis.analysis_status, "completed")
            self.assertEqual(len(saved_analysis.segmentation_results), 1)
            self.assertEqual(len(saved_analysis.geometry_results), 1)
            self.assertEqual(len(saved_analysis.stenosis_results), 1)

    def test_email_uniqueness_and_foreign_key_enforcement(self):
        with self.session_factory() as session:
            session.add(
                User(
                    id="first",
                    name="First",
                    email="same@example.test",
                    hashed_password="hash",
                )
            )
            session.commit()
            session.add(
                User(
                    id="second",
                    name="Second",
                    email="same@example.test",
                    hashed_password="hash",
                )
            )
            with self.assertRaises(IntegrityError):
                session.commit()
            session.rollback()

            session.add(
                Case(
                    user_id="missing-user",
                    case_name="Invalid Case",
                    status="Created",
                )
            )
            with self.assertRaises(IntegrityError):
                session.commit()
            session.rollback()

    def test_reinitialization_preserves_existing_case(self):
        with self.session_factory() as session:
            user = User(
                id="preserve-user",
                name="Preserve",
                email="preserve@example.test",
                hashed_password="hash",
            )
            user.cases.append(Case(case_name="Keep me", status="Created"))
            session.add(user)
            session.commit()

        initialize_database(self.engine)
        with self.session_factory() as session:
            cases = list(session.scalars(select(Case)))
        self.assertEqual([case.case_name for case in cases], ["Keep me"])


if __name__ == "__main__":
    unittest.main()
