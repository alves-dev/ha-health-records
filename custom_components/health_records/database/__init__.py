"""SQLite storage for Health Records."""

from __future__ import annotations
import asyncio
from pathlib import Path
import unicodedata
import uuid
import aiosqlite

SCHEMA = """
CREATE TABLE IF NOT EXISTS persons(id TEXT PRIMARY KEY,ha_person_key TEXT UNIQUE NOT NULL,entity_id TEXT NOT NULL,name TEXT NOT NULL,archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)),created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS categories(id TEXT PRIMARY KEY,name TEXT NOT NULL,normalized_name TEXT UNIQUE NOT NULL,icon TEXT NOT NULL,description TEXT,archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)),created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY,person_id TEXT NOT NULL REFERENCES persons(id),category_id TEXT NOT NULL REFERENCES categories(id),date TEXT NOT NULL,title TEXT NOT NULL,description TEXT,professional TEXT,location TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS record_references(id TEXT PRIMARY KEY,record_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,name TEXT NOT NULL,url TEXT NOT NULL,sort_order INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS custom_fields(id TEXT PRIMARY KEY,category_id TEXT NOT NULL REFERENCES categories(id),field_key TEXT NOT NULL,name TEXT NOT NULL,description TEXT,type TEXT NOT NULL,unit TEXT,required INTEGER NOT NULL DEFAULT 0 CHECK(required IN (0,1)),sort_order INTEGER NOT NULL DEFAULT 0,group_name TEXT,chart_enabled INTEGER NOT NULL DEFAULT 0 CHECK(chart_enabled IN (0,1)),config_json TEXT NOT NULL DEFAULT '{}',archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)),created_at TEXT NOT NULL,updated_at TEXT NOT NULL,UNIQUE(category_id,field_key));
CREATE TABLE IF NOT EXISTS record_field_values(record_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,field_id TEXT NOT NULL REFERENCES custom_fields(id) ON DELETE RESTRICT,value_json TEXT NOT NULL,PRIMARY KEY(record_id,field_id));
CREATE TABLE IF NOT EXISTS tags(id TEXT PRIMARY KEY,name TEXT NOT NULL,normalized_name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS record_tags(record_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,tag_id TEXT NOT NULL REFERENCES tags(id) ON DELETE RESTRICT,PRIMARY KEY(record_id,tag_id));
CREATE INDEX IF NOT EXISTS idx_records_person_date ON records(person_id,date,id);
CREATE INDEX IF NOT EXISTS idx_records_category_date ON records(category_id,date,id);
CREATE INDEX IF NOT EXISTS idx_records_date ON records(date,id);
CREATE INDEX IF NOT EXISTS idx_fields_category_order ON custom_fields(category_id,sort_order);
CREATE INDEX IF NOT EXISTS idx_refs_record ON record_references(record_id);
CREATE INDEX IF NOT EXISTS idx_values_field ON record_field_values(field_id);
CREATE INDEX IF NOT EXISTS idx_tags_tag ON record_tags(tag_id);
"""
SEEDS = [
    ("Consultas médicas", "mdi:stethoscope"),
    ("Exames laboratoriais", "mdi:test-tube"),
    ("Oftalmologia", "mdi:eye"),
    ("Odontologia", "mdi:tooth"),
    ("Vacinas", "mdi:needle"),
    ("Cirurgias", "mdi:hospital-box"),
    ("Tratamentos", "mdi:pill"),
    ("Outros", "mdi:folder"),
]


class Database:
    """A single serialized async SQLite connection."""

    def __init__(self, path: Path):
        self.path = path
        self.conn = None
        self.lock = asyncio.Lock()

    async def async_open(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.create_function("casefold", 1, norm, deterministic=True)
        await self.conn.execute("PRAGMA foreign_keys=ON")
        await self.conn.execute("PRAGMA busy_timeout=5000")
        await self.conn.execute("PRAGMA journal_mode=WAL")
        version = (await (await self.conn.execute("PRAGMA user_version")).fetchone())[0]
        if version > 1:
            raise RuntimeError("Database schema is newer than this integration")
        async with self.lock:
            try:
                await self.conn.executescript(
                    "BEGIN IMMEDIATE;\n" + SCHEMA + "\nPRAGMA user_version=1;\nCOMMIT;"
                )
            except Exception:
                await self.conn.rollback()
                raise
        await self.seed()

    async def seed(self):
        now = utcnow()
        async with self.lock:
            n = (await (await self.conn.execute("SELECT count(*) FROM categories")).fetchone())[0]
            if n:
                return
            for name, icon in SEEDS:
                await self.conn.execute(
                    "INSERT INTO categories VALUES(?,?,?,?,NULL,0,?,?)",
                    (str(uuid.uuid4()), name, norm(name), icon, now, now),
                )
            row = await (
                await self.conn.execute(
                    "SELECT id FROM categories WHERE normalized_name=?", (norm("Oftalmologia"),)
                )
            ).fetchone()
            fields = [
                ("od_sphere", "OD", "Esférico", "decimal", "D"),
                ("od_cylinder", "OD", "Cilíndrico", "decimal", "D"),
                ("od_axis", "OD", "Eixo", "integer", "°"),
                ("od_add", "OD", "Adição", "decimal", "D"),
                ("oe_sphere", "OE", "Esférico", "decimal", "D"),
                ("oe_cylinder", "OE", "Cilíndrico", "decimal", "D"),
                ("oe_axis", "OE", "Eixo", "integer", "°"),
                ("oe_add", "OE", "Adição", "decimal", "D"),
                ("pupillary_distance", "Geral", "Distância pupilar total", "decimal", "mm"),
            ]
            for key, group, name, typ, unit in fields:
                await self.conn.execute(
                    "INSERT INTO custom_fields(id,category_id,field_key,name,type,unit,group_name,chart_enabled,config_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?,1,?,?,?)",
                    (str(uuid.uuid4()), row["id"], key, name, typ, unit, group, "{}", now, now),
                )
            await self.conn.commit()

    async def close(self):
        if self.conn:
            await self.conn.close()
            self.conn = None


def utcnow():
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())
