"""Versioned, validated JSON backup and atomic restore."""

import asyncio
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import aiosqlite

from .database import SCHEMA
from .validators import InvalidInput, validate_record

TABLES = ("persons", "categories", "custom_fields", "tags", "records", "record_references", "record_field_values", "record_tags")
DELETE_ORDER = tuple(reversed(TABLES))
MAX_BYTES = 20 * 1024 * 1024


def _validated(envelope):
    if not isinstance(envelope, dict) or set(envelope) != {"schema_version", "exported_at", "data"} or envelope["schema_version"] != 1:
        raise InvalidInput("unsupported backup format")
    try:
        if len(json.dumps(envelope, ensure_ascii=False, allow_nan=False).encode()) > MAX_BYTES:
            raise InvalidInput("backup exceeds 20 MiB")
    except (TypeError, ValueError) as err:
        raise InvalidInput("invalid backup JSON") from err
    data = envelope["data"]
    if not isinstance(data, dict) or set(data) != set(TABLES):
        raise InvalidInput("invalid backup tables")
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(SCHEMA)
        for table in TABLES:
            columns = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
            rows = data[table]
            if not isinstance(rows, list) or any(not isinstance(row, dict) or set(row) != set(columns) for row in rows):
                raise InvalidInput(f"invalid {table} rows")
            sql = f"INSERT INTO {table}({','.join(columns)}) VALUES({','.join('?' for _ in columns)})"
            for row in rows:
                if table == "record_references":
                    parsed = urlsplit(row["url"])
                    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
                        raise InvalidInput("invalid reference URL")
                if table == "record_field_values":
                    json.loads(row["value_json"])
                conn.execute(sql, tuple(row[column] for column in columns))
        if conn.execute("PRAGMA foreign_key_check").fetchone():
            raise InvalidInput("backup contains broken references")
        from .services import _field_value

        for record in data["records"]:
            refs = [
                {"name": row["name"], "url": row["url"]}
                for row in data["record_references"]
                if row["record_id"] == record["id"]
            ]
            tags = [
                tag["name"]
                for relation in data["record_tags"]
                if relation["record_id"] == record["id"]
                for tag in data["tags"]
                if tag["id"] == relation["tag_id"]
            ]
            values = {
                row["field_id"]: json.loads(row["value_json"])
                for row in data["record_field_values"]
                if row["record_id"] == record["id"]
            }
            validate_record({**{key: record[key] for key in ("person_id", "category_id", "date", "title", "description", "professional", "location")}, "references": refs, "tags": tags, "custom_values": values})
            for field_id, value in values.items():
                field = next(field for field in data["custom_fields"] if field["id"] == field_id)
                if field["category_id"] != record["category_id"]:
                    raise InvalidInput("field belongs to another category")
                _field_value(field, value)
        return {table: len(data[table]) for table in TABLES}
    except (sqlite3.Error, TypeError, ValueError, KeyError) as err:
        if isinstance(err, InvalidInput):
            raise
        raise InvalidInput("invalid backup data") from err
    finally:
        conn.close()


async def validate_backup(envelope):
    return {"valid": True, "counts": await asyncio.to_thread(_validated, envelope)}


async def export_data(svc):
    async with svc.db.lock:
        data = {table: [dict(row) for row in await (await svc.db.conn.execute(f"SELECT * FROM {table}")).fetchall()] for table in TABLES}
    return {"schema_version": 1, "exported_at": datetime.now(timezone.utc).isoformat(), "data": data}


async def import_data(svc, envelope, mode, confirm):
    counts = await asyncio.to_thread(_validated, envelope)
    if mode not in ("merge", "replace") or confirm is not True:
        raise InvalidInput("import mode and confirmation required")
    data = envelope["data"]
    db = svc.db
    async with db.lock:
        if mode == "replace":
            destination = Path(str(db.path) + ".pre-import-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".db")
            target = await aiosqlite.connect(destination)
            try:
                await db.conn.backup(target)
            finally:
                await target.close()
        await db.conn.execute("BEGIN IMMEDIATE")
        try:
            if mode == "replace":
                for table in DELETE_ORDER:
                    await db.conn.execute(f"DELETE FROM {table}")
            for table in TABLES:
                columns = list(data[table][0]) if data[table] else []
                if not columns:
                    continue
                insert = f"INSERT INTO {table}({','.join(columns)}) VALUES({','.join('?' for _ in columns)})"
                for row in data[table]:
                    if mode == "merge":
                        key_columns = ("record_id", "field_id") if table == "record_field_values" else ("record_id", "tag_id") if table == "record_tags" else ("id",)
                        where = " AND ".join(f"{column}=?" for column in key_columns)
                        old = await (await db.conn.execute(f"SELECT * FROM {table} WHERE {where}", tuple(row[key] for key in key_columns))).fetchone()
                        if old:
                            if dict(old) != row:
                                raise InvalidInput("backup conflicts with existing data")
                            continue
                    await db.conn.execute(insert, tuple(row[column] for column in columns))
            if await (await db.conn.execute("PRAGMA foreign_key_check")).fetchone():
                raise InvalidInput("backup contains broken references")
            await db.conn.commit()
        except Exception:
            await db.conn.rollback()
            raise
    return {"success": True, "counts": counts}
