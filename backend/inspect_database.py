import argparse
import sqlite3
import sys
from pathlib import Path

from sqlalchemy.engine import make_url

from app.core.config import DATABASE_URL


def _configured_path() -> Path:
    url = make_url(DATABASE_URL)
    if url.get_backend_name() != "sqlite" or not url.database:
        raise ValueError("The configured database is not a file-backed SQLite database.")
    if url.database == ":memory:":
        raise ValueError("The configured SQLite database is in memory and has no file.")
    path = Path(url.database)
    if not path.is_absolute():
        raise ValueError(
            "DATABASE_URL uses a relative path whose location depends on the "
            "backend working directory. Pass --database with the resolved file path."
        )
    return path.resolve()


def _identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _print_schema(connection: sqlite3.Connection, table: str) -> None:
    print(f"\n[{table}]")
    for column in connection.execute(
        f"PRAGMA table_info({_identifier(table)})"
    ):
        _, name, column_type, not_null, default, primary_key = column
        flags = []
        if primary_key:
            flags.append("PK")
        if not_null:
            flags.append("NOT NULL")
        if default is not None:
            flags.append(f"DEFAULT {default}")
        suffix = f" ({', '.join(flags)})" if flags else ""
        print(f"  {name}: {column_type or 'untyped'}{suffix}")

    for foreign_key in connection.execute(
        f"PRAGMA foreign_key_list({_identifier(table)})"
    ):
        _, _, referenced_table, from_column, to_column, _, on_delete, _ = foreign_key
        print(
            f"  FK {from_column} -> {referenced_table}.{to_column} "
            f"(ON DELETE {on_delete})"
        )


def _print_safe_records(connection: sqlite3.Connection, tables: set[str]) -> None:
    if {"cases", "users"}.issubset(tables):
        print("\nCases and owners (credentials are never selected):")
        rows = connection.execute(
            """
            SELECT cases.id, cases.case_name, cases.user_id, users.name, cases.status,
                   cases.created_at
            FROM cases
            JOIN users ON users.id = cases.user_id
            ORDER BY cases.created_at DESC, cases.id DESC
            """
        )
        for row in rows:
            print(
                f"  case={row[0]} name={row[1]!r} owner_id={row[2]} "
                f"owner_name={row[3]!r} status={row[4]!r} created={row[5]}"
            )

    if "uploaded_images" in tables:
        print("\nUploaded image metadata:")
        rows = connection.execute(
            """
            SELECT id, case_id, original_filename, file_format, width, height,
                   file_size, uploaded_at
            FROM uploaded_images
            ORDER BY uploaded_at DESC, id DESC
            """
        )
        for row in rows:
            print(
                f"  image={row[0]} case={row[1]} file={row[2]!r} "
                f"format={row[3]} size={row[4]}x{row[5]} px "
                f"bytes={row[6]} uploaded={row[7]}"
            )

    if "analyses" in tables:
        print("\nSaved analyses:")
        rows = connection.execute(
            """
            SELECT id, case_id, image_id, model_name, analysis_status,
                   started_at, completed_at
            FROM analyses
            ORDER BY created_at DESC, id DESC
            """
        )
        for row in rows:
            print(
                f"  analysis={row[0]} case={row[1]} image={row[2]} "
                f"model={row[3]!r} status={row[4]!r} "
                f"started={row[5]} completed={row[6]}"
            )


def inspect_database(database_path: Path) -> None:
    if not database_path.is_file():
        raise FileNotFoundError(
            f"Database file not found: {database_path}. "
            "This utility is read-only and will not create it."
        )

    connection = sqlite3.connect(
        f"{database_path.resolve().as_uri()}?mode=ro",
        uri=True,
    )
    try:
        connection.execute("PRAGMA query_only = ON")
        tables = {
            row[0]
            for row in connection.execute(
                """
                SELECT name FROM sqlite_master
                WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            )
        }
        print(f"Database: {database_path.resolve()}")
        print("Mode: read-only")
        print(f"Tables found: {len(tables)}")
        for table in sorted(tables):
            _print_schema(connection, table)
            count = connection.execute(
                f"SELECT COUNT(*) FROM {_identifier(table)}"
            ).fetchone()[0]
            print(f"  records: {count}")
        _print_safe_records(connection, tables)
        print("\nPassword hashes, refresh-token hashes, and tokens are not displayed.")
    finally:
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect the local SQLite database without modifying it."
    )
    parser.add_argument(
        "--database",
        type=Path,
        help="Inspect another SQLite file; defaults to the configured database.",
    )
    arguments = parser.parse_args()
    try:
        inspect_database(arguments.database.resolve() if arguments.database else _configured_path())
    except (OSError, sqlite3.Error, ValueError) as error:
        print(f"Database inspection failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
