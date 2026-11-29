from sqlalchemy import inspect, select
from sqlalchemy.exc import SQLAlchemyError

from app.db.base import Base
from app.db.models import SchemaVersion
from app.db.session import engine


DATABASE_SCHEMA_VERSION = 1


def initialize_database(database_engine=engine):
    inspector = inspect(database_engine)
    existing_tables = set(inspector.get_table_names())

    if existing_tables and "schema_versions" not in existing_tables:
        raise RuntimeError(
            "An unversioned, non-empty local database was found. "
            "Back it up and add an explicit migration before startup."
        )

    if "schema_versions" in existing_tables:
        with database_engine.connect() as connection:
            version = connection.execute(
                select(SchemaVersion.version).where(SchemaVersion.id == 1)
            ).scalar_one_or_none()

        if version is not None and version != DATABASE_SCHEMA_VERSION:
            raise RuntimeError(
                f"Database schema version {version} is not supported; "
                f"this application requires version {DATABASE_SCHEMA_VERSION}. "
                "Apply an explicit migration; the database was not reset."
            )

    try:
        Base.metadata.create_all(database_engine)
        with database_engine.begin() as connection:
            version = connection.execute(
                select(SchemaVersion.version).where(SchemaVersion.id == 1)
            ).scalar_one_or_none()
            if version is None:
                connection.execute(
                    SchemaVersion.__table__.insert().values(
                        id=1, version=DATABASE_SCHEMA_VERSION
                    )
                )
    except SQLAlchemyError as error:
        raise RuntimeError(f"Local database initialization failed: {error}") from error
