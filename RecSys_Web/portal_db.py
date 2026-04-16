from __future__ import annotations

import os
import sqlite3
import time
from collections import OrderedDict
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

try:
    import pymysql
    from pymysql.cursors import DictCursor
except Exception:  # pragma: no cover - optional dependency
    pymysql = None
    DictCursor = None


class CompatRow(Mapping[str, Any]):
    def __init__(self, data: Mapping[str, Any] | sqlite3.Row | None):
        ordered = OrderedDict()
        if data:
            if isinstance(data, sqlite3.Row):
                for key in data.keys():
                    ordered[str(key)] = data[key]
            else:
                for key, value in dict(data).items():
                    ordered[str(key)] = value
        self._data = ordered
        self._values = list(ordered.values())

    def __getitem__(self, key: str | int) -> Any:
        if isinstance(key, int):
            return self._values[key]
        return self._data[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def keys(self):
        return self._data.keys()

    def items(self):
        return self._data.items()

    def values(self):
        return self._data.values()


class CompatCursor:
    def __init__(self, cursor: Any):
        self._cursor = cursor

    @property
    def lastrowid(self) -> int:
        return int(getattr(self._cursor, "lastrowid", 0) or 0)

    @property
    def rowcount(self) -> int:
        return int(getattr(self._cursor, "rowcount", 0) or 0)

    def fetchone(self) -> CompatRow | None:
        row = self._cursor.fetchone()
        if row is None:
            return None
        return CompatRow(row)

    def fetchall(self) -> list[CompatRow]:
        rows = self._cursor.fetchall() or []
        return [CompatRow(row) for row in rows]


class CompatConnection:
    def __init__(self, backend: str, connection: Any):
        self.backend = backend
        self._connection = connection

    def _adapt_sql(self, sql: str) -> str:
        if self.backend != "mysql":
            return sql
        return sql.replace("?", "%s")

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> CompatCursor:
        sql = self._adapt_sql(sql)
        if self.backend == "sqlite":
            cursor = self._execute_sqlite_with_retry(sql, params)
        else:
            cursor = self._connection.cursor()
            cursor.execute(sql, tuple(params))
        return CompatCursor(cursor)

    def executemany(self, sql: str, params_seq: list[tuple[Any, ...]]):
        sql = self._adapt_sql(sql)
        if self.backend == "sqlite":
            cursor = self._executemany_sqlite_with_retry(sql, params_seq)
        else:
            cursor = self._connection.cursor()
            cursor.executemany(sql, params_seq)
        return CompatCursor(cursor)

    @staticmethod
    def _is_sqlite_locked_error(exc: Exception) -> bool:
        text = str(exc or "").lower()
        return "database is locked" in text or "database table is locked" in text

    def _execute_sqlite_with_retry(self, sql: str, params: tuple[Any, ...] | list[Any]):
        last_exc: Exception | None = None
        for idx in range(8):
            try:
                return self._connection.execute(sql, params)
            except sqlite3.OperationalError as exc:
                if not self._is_sqlite_locked_error(exc):
                    raise
                last_exc = exc
                time.sleep(min(0.06 * (idx + 1), 0.4))
        if last_exc is not None:
            raise last_exc
        raise sqlite3.OperationalError("database is locked")

    def _executemany_sqlite_with_retry(self, sql: str, params_seq: list[tuple[Any, ...]]):
        last_exc: Exception | None = None
        for idx in range(8):
            try:
                return self._connection.executemany(sql, params_seq)
            except sqlite3.OperationalError as exc:
                if not self._is_sqlite_locked_error(exc):
                    raise
                last_exc = exc
                time.sleep(min(0.06 * (idx + 1), 0.4))
        if last_exc is not None:
            raise last_exc
        raise sqlite3.OperationalError("database is locked")

    def executescript(self, script: str) -> None:
        if self.backend == "sqlite":
            self._connection.executescript(script)
            return
        statements = [part.strip() for part in script.split(";") if part.strip()]
        cursor = self._connection.cursor()
        for statement in statements:
            cursor.execute(statement)

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> "CompatConnection":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        self.close()


def create_sqlite_connection(db_path: Path) -> CompatConnection:
    connection = sqlite3.connect(db_path, timeout=20.0)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=NORMAL")
        connection.execute("PRAGMA busy_timeout=20000")
    except Exception:
        pass
    return CompatConnection("sqlite", connection)


def create_mysql_connection(
    *,
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    charset: str = "utf8mb4",
) -> CompatConnection:
    if pymysql is None or DictCursor is None:
        raise RuntimeError("pymysql_not_installed")
    connection = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset=charset,
        cursorclass=DictCursor,
        autocommit=False,
    )
    return CompatConnection("mysql", connection)


def ensure_mysql_database(
    *,
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    charset: str = "utf8mb4",
) -> None:
    if pymysql is None or DictCursor is None:
        raise RuntimeError("pymysql_not_installed")
    server_conn = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        charset=charset,
        cursorclass=DictCursor,
        autocommit=True,
    )
    try:
        with server_conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET {charset} COLLATE {charset}_unicode_ci"
            )
    finally:
        server_conn.close()


def resolve_backend() -> str:
    return (os.environ.get("PORTAL_DB_BACKEND", "sqlite") or "sqlite").strip().lower()
