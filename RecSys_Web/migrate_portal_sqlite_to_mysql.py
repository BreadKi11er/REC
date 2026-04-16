from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

from portal_db import create_mysql_connection, create_sqlite_connection
from portal_service import PortalService

TABLES_COPY_ORDER = [
    "users",
    "auth_tokens",
    "forum_categories",
    "forum_posts",
    "forum_comments",
    "forum_likes",
    "news_sources",
    "news_items",
]

TABLES_CLEAR_ORDER = [
    "news_items",
    "forum_likes",
    "forum_comments",
    "forum_posts",
    "auth_tokens",
    "news_sources",
    "forum_categories",
    "users",
]

AUTO_ID_TABLES = {
    "users",
    "forum_categories",
    "forum_posts",
    "forum_comments",
    "news_sources",
    "news_items",
}


def chunked(values: list[tuple[Any, ...]], size: int):
    for idx in range(0, len(values), size):
        yield values[idx : idx + size]


def ensure_mysql_schema(base_dir: Path, args: argparse.Namespace) -> None:
    env_keys = [
        "PORTAL_DB_BACKEND",
        "PORTAL_DB_HOST",
        "PORTAL_DB_PORT",
        "PORTAL_DB_NAME",
        "PORTAL_DB_USER",
        "PORTAL_DB_PASSWORD",
    ]
    backup = {key: os.environ.get(key) for key in env_keys}

    os.environ["PORTAL_DB_BACKEND"] = "mysql"
    os.environ["PORTAL_DB_HOST"] = args.mysql_host
    os.environ["PORTAL_DB_PORT"] = str(args.mysql_port)
    os.environ["PORTAL_DB_NAME"] = args.mysql_name
    os.environ["PORTAL_DB_USER"] = args.mysql_user
    os.environ["PORTAL_DB_PASSWORD"] = args.mysql_password

    try:
        PortalService(str(base_dir))
    finally:
        for key, value in backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def clear_mysql_tables(dst_conn, truncate: bool) -> None:
    if not truncate:
        return
    for table in TABLES_CLEAR_ORDER:
        dst_conn.execute(f"DELETE FROM {table}")
        if table in AUTO_ID_TABLES:
            dst_conn.execute(f"ALTER TABLE {table} AUTO_INCREMENT = 1")


def copy_table(src_conn, dst_conn, table: str, batch_size: int) -> int:
    rows = src_conn.execute(f"SELECT * FROM {table}").fetchall()
    if not rows:
        return 0

    columns = list(rows[0].keys())
    placeholder = ", ".join(["?"] * len(columns))
    col_sql = ", ".join(columns)
    sql = f"INSERT INTO {table} ({col_sql}) VALUES ({placeholder})"
    payload = [tuple(row.get(col) for col in columns) for row in rows]

    for batch in chunked(payload, max(1, batch_size)):
        dst_conn.executemany(sql, batch)
    return len(payload)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Migrate portal/forum/news data from SQLite to MySQL."
    )
    parser.add_argument("--sqlite-path", default="acg_portal.sqlite3", help="Path to sqlite DB file.")
    parser.add_argument("--mysql-host", default=os.environ.get("PORTAL_DB_HOST", "127.0.0.1"))
    parser.add_argument("--mysql-port", type=int, default=int(os.environ.get("PORTAL_DB_PORT", "3306")))
    parser.add_argument("--mysql-name", default=os.environ.get("PORTAL_DB_NAME", "acg_portal"))
    parser.add_argument("--mysql-user", default=os.environ.get("PORTAL_DB_USER", "root"))
    parser.add_argument("--mysql-password", default=os.environ.get("PORTAL_DB_PASSWORD", ""))
    parser.add_argument(
        "--no-truncate",
        action="store_true",
        help="Do not clear MySQL tables before import.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=500,
        help="Insert batch size per executemany.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent
    sqlite_path = Path(args.sqlite_path)
    if not sqlite_path.is_absolute():
        sqlite_path = base_dir / sqlite_path
    sqlite_path = sqlite_path.resolve()

    if not sqlite_path.exists():
        raise FileNotFoundError(f"sqlite_not_found: {sqlite_path}")

    print(f"[migrate] sqlite source: {sqlite_path}")
    print(
        "[migrate] mysql target: "
        f"{args.mysql_user}@{args.mysql_host}:{args.mysql_port}/{args.mysql_name}"
    )

    ensure_mysql_schema(base_dir, args)

    migrated: dict[str, int] = {}
    with create_sqlite_connection(sqlite_path) as src_conn, create_mysql_connection(
        host=args.mysql_host,
        port=args.mysql_port,
        user=args.mysql_user,
        password=args.mysql_password,
        database=args.mysql_name,
    ) as dst_conn:
        dst_conn.execute("SET FOREIGN_KEY_CHECKS = 0")
        clear_mysql_tables(dst_conn, truncate=not args.no_truncate)

        for table in TABLES_COPY_ORDER:
            count = copy_table(src_conn, dst_conn, table, args.batch_size)
            migrated[table] = count
            print(f"[migrate] {table}: {count} rows")

        dst_conn.execute("SET FOREIGN_KEY_CHECKS = 1")

    total_rows = sum(migrated.values())
    print(f"[migrate] done, total rows: {total_rows}")


if __name__ == "__main__":
    main()
