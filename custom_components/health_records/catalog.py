"""Category, custom field, and tag operations."""

import json
import uuid
from .database import norm, utcnow
from .errors import Conflict, InUse, NotFound
from .validators import InvalidInput, text

FIELD_TYPES = frozenset({"short_text", "long_text", "integer", "decimal", "date", "boolean", "single_select", "multi_select"})


def _uuid(value):
    try:
        return str(uuid.UUID(value))
    except (TypeError, ValueError, AttributeError) as err:
        raise InvalidInput("invalid ID") from err


def _category(data, partial=False):
    allowed = {"name", "icon", "description", "archived"}
    if not isinstance(data, dict) or set(data) - allowed:
        raise InvalidInput("invalid category")
    out = {}
    if "name" in data or not partial:
        out["name"] = text(data.get("name"), "name", 200, True)
        out["normalized_name"] = norm(out["name"])
    if "icon" in data or not partial:
        out["icon"] = text(data.get("icon", "mdi:folder"), "icon", 100, True)
        if not out["icon"].startswith("mdi:"):
            raise InvalidInput("icon must be mdi")
    if "description" in data or not partial:
        out["description"] = text(data.get("description"), "description", 2000)
    if "archived" in data:
        if not isinstance(data["archived"], bool):
            raise InvalidInput("archived must be boolean")
        out["archived"] = int(data["archived"])
    return out


def _field(data, partial=False):
    allowed = {"field_key", "name", "description", "type", "unit", "required", "sort_order", "group_name", "chart_enabled", "config", "archived"}
    if not isinstance(data, dict) or set(data) - allowed:
        raise InvalidInput("invalid field")
    out = {}
    for key, maximum, required in (("field_key", 80, True), ("name", 200, True), ("description", 2000, False), ("unit", 40, False), ("group_name", 100, False)):
        if key in data or (not partial and required):
            out[key] = text(data.get(key), key, maximum, required)
    if "type" in data or not partial:
        if data.get("type") not in FIELD_TYPES:
            raise InvalidInput("invalid field type")
        out["type"] = data["type"]
    for key in ("required", "chart_enabled", "archived"):
        if key in data:
            if not isinstance(data[key], bool):
                raise InvalidInput(f"{key} must be boolean")
            out[key] = int(data[key])
    if "sort_order" in data:
        if type(data["sort_order"]) is not int or abs(data["sort_order"]) > 100000:
            raise InvalidInput("invalid sort order")
        out["sort_order"] = data["sort_order"]
    if "config" in data:
        config = data["config"]
        if not isinstance(config, dict) or set(config) - {"min", "max", "precision", "options"}:
            raise InvalidInput("invalid field config")
        options = config.get("options", [])
        if not isinstance(options, list) or len(options) > 100 or any(not isinstance(o, dict) or set(o) - {"id", "label", "archived"} or not isinstance(o.get("id"), str) or not isinstance(o.get("label"), str) for o in options):
            raise InvalidInput("invalid options")
        if len({o["id"] for o in options}) != len(options):
            raise InvalidInput("duplicate option IDs")
        out["config_json"] = json.dumps(config, ensure_ascii=False, allow_nan=False)
    if out.get("chart_enabled") and not partial and out.get("type") not in ("integer", "decimal"):
        raise InvalidInput("only numeric fields can be charted")
    return out


class CatalogMixin:
    async def create_category(self, data):
        parsed = _category(data)
        now, identifier = utcnow(), str(uuid.uuid4())
        async with self.db.lock:
            try:
                await self.db.conn.execute("INSERT INTO categories(id,name,normalized_name,icon,description,archived,created_at,updated_at) VALUES(?,?,?,?,?,0,?,?)", (identifier, parsed["name"], parsed["normalized_name"], parsed["icon"], parsed["description"], now, now))
                await self.db.conn.commit()
            except Exception:
                await self.db.conn.rollback()
                raise
        return await self.get_category(identifier)

    async def get_category(self, identifier):
        _uuid(identifier)
        async with self.db.lock:
            row = await (await self.db.conn.execute("SELECT * FROM categories WHERE id=?", (identifier,))).fetchone()
        if not row:
            raise NotFound()
        return dict(row)

    async def update_category(self, identifier, expected, data):
        _uuid(identifier)
        parsed = _category(data, True)
        if not parsed:
            raise InvalidInput("no changes")
        async with self.db.lock:
            row = await (await self.db.conn.execute("SELECT * FROM categories WHERE id=?", (identifier,))).fetchone()
            if not row:
                raise NotFound()
            if row["updated_at"] != expected:
                raise Conflict()
            parsed["updated_at"] = utcnow()
            assignments = ",".join(f"{key}=?" for key in parsed)
            await self.db.conn.execute(f"UPDATE categories SET {assignments} WHERE id=?", (*parsed.values(), identifier))
            await self.db.conn.commit()
        return await self.get_category(identifier)

    async def delete_category(self, identifier):
        _uuid(identifier)
        async with self.db.lock:
            for table in ("records", "custom_fields"):
                count = (await (await self.db.conn.execute(f"SELECT count(*) FROM {table} WHERE category_id=?", (identifier,))).fetchone())[0]
                if count:
                    raise InUse()
            cursor = await self.db.conn.execute("DELETE FROM categories WHERE id=?", (identifier,))
            await self.db.conn.commit()
        if not cursor.rowcount:
            raise NotFound()
        return {"success": True}

    async def create_field(self, category_id, data):
        _uuid(category_id)
        parsed = _field(data)
        now, identifier = utcnow(), str(uuid.uuid4())
        async with self.db.lock:
            if not await (await self.db.conn.execute("SELECT 1 FROM categories WHERE id=?", (category_id,))).fetchone():
                raise NotFound()
            values = {"id": identifier, "category_id": category_id, "required": 0, "sort_order": 0, "chart_enabled": 0, "config_json": "{}", "archived": 0, "created_at": now, "updated_at": now, **parsed}
            columns = ",".join(values)
            marks = ",".join("?" for _ in values)
            await self.db.conn.execute(f"INSERT INTO custom_fields({columns}) VALUES({marks})", tuple(values.values()))
            await self.db.conn.commit()
        return await self.get_field(identifier)

    async def get_field(self, identifier):
        _uuid(identifier)
        async with self.db.lock:
            row = await (await self.db.conn.execute("SELECT * FROM custom_fields WHERE id=?", (identifier,))).fetchone()
        if not row:
            raise NotFound()
        return {**dict(row), "config": json.loads(row["config_json"])}

    async def update_field(self, identifier, expected, data):
        _uuid(identifier)
        parsed = _field(data, True)
        if not parsed:
            raise InvalidInput("no changes")
        async with self.db.lock:
            row = await (await self.db.conn.execute("SELECT * FROM custom_fields WHERE id=?", (identifier,))).fetchone()
            if not row:
                raise NotFound()
            if row["updated_at"] != expected:
                raise Conflict()
            if parsed.get("chart_enabled") and parsed.get("type", row["type"]) not in ("integer", "decimal"):
                raise InvalidInput("only numeric fields can be charted")
            used = (await (await self.db.conn.execute("SELECT count(*) FROM record_field_values WHERE field_id=?", (identifier,))).fetchone())[0]
            if used and ("type" in parsed and parsed["type"] != row["type"] or "unit" in parsed and parsed["unit"] != row["unit"]):
                raise InUse()
            if used and "config_json" in parsed:
                old = {o["id"] for o in json.loads(row["config_json"]).get("options", [])}
                new = {o["id"] for o in json.loads(parsed["config_json"]).get("options", [])}
                if old - new:
                    raise InUse()
            parsed["updated_at"] = utcnow()
            assignments = ",".join(f"{key}=?" for key in parsed)
            await self.db.conn.execute(f"UPDATE custom_fields SET {assignments} WHERE id=?", (*parsed.values(), identifier))
            await self.db.conn.commit()
        return await self.get_field(identifier)

    async def delete_field(self, identifier):
        _uuid(identifier)
        async with self.db.lock:
            if (await (await self.db.conn.execute("SELECT count(*) FROM record_field_values WHERE field_id=?", (identifier,))).fetchone())[0]:
                raise InUse()
            cursor = await self.db.conn.execute("DELETE FROM custom_fields WHERE id=?", (identifier,))
            await self.db.conn.commit()
        if not cursor.rowcount:
            raise NotFound()
        return {"success": True}

    async def list_tags(self, query=""):
        if not isinstance(query, str) or len(query) > 80:
            raise InvalidInput("invalid query")
        async with self.db.lock:
            rows = await (await self.db.conn.execute("SELECT * FROM tags ORDER BY name COLLATE NOCASE")).fetchall()
        return {"items": [dict(r) for r in rows if norm(query) in norm(r["name"])]}

    async def update_tag(self, identifier, name):
        _uuid(identifier)
        name = text(name, "name", 80, True)
        async with self.db.lock:
            cursor = await self.db.conn.execute("UPDATE tags SET name=?,normalized_name=? WHERE id=?", (name, norm(name), identifier))
            await self.db.conn.commit()
        if not cursor.rowcount:
            raise NotFound()
        return {"id": identifier, "name": name, "normalized_name": norm(name)}

    async def delete_tag(self, identifier, confirm_unlink=False):
        _uuid(identifier)
        async with self.db.lock:
            used = (await (await self.db.conn.execute("SELECT count(*) FROM record_tags WHERE tag_id=?", (identifier,))).fetchone())[0]
            if used and not confirm_unlink:
                raise InUse()
            if used:
                await self.db.conn.execute("DELETE FROM record_tags WHERE tag_id=?", (identifier,))
            cursor = await self.db.conn.execute("DELETE FROM tags WHERE id=?", (identifier,))
            await self.db.conn.commit()
        if not cursor.rowcount:
            raise NotFound()
        return {"success": True}
