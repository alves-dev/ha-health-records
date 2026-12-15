"""Domain operations; WebSocket handlers never contain SQL."""

from __future__ import annotations
import json
import uuid
from .database import utcnow, norm
from .validators import validate_record, InvalidInput
from .catalog import CatalogMixin
from .errors import Conflict, NotFound


class RecordsService(CatalogMixin):
    def __init__(self, db):
        self.db = db

    async def persons(self, archived=False):
        q = (
            "SELECT * FROM persons"
            + ("" if archived else " WHERE archived=0")
            + " ORDER BY name COLLATE NOCASE"
        )
        async with self.db.lock:
            return [dict(r) for r in await (await self.db.conn.execute(q)).fetchall()]

    async def categories(self, archived=False):
        q = (
            "SELECT * FROM categories"
            + ("" if archived else " WHERE archived=0")
            + " ORDER BY name COLLATE NOCASE"
        )
        async with self.db.lock:
            return [dict(r) for r in await (await self.db.conn.execute(q)).fetchall()]

    async def fields(self, category_id, archived=False):
        query = "SELECT * FROM custom_fields WHERE category_id=?"
        if not archived:
            query += " AND archived=0"
        query += " ORDER BY sort_order, name"
        async with self.db.lock:
            rows = await (await self.db.conn.execute(query, (category_id,))).fetchall()
        return [{**dict(row), "config": json.loads(row["config_json"])} for row in rows]

    async def create_record(self, data):
        d = validate_record(data)
        now = utcnow()
        rid = str(uuid.uuid4())
        c = self.db.conn
        async with self.db.lock:
            await c.execute("BEGIN IMMEDIATE")
            try:
                p = await (
                    await c.execute(
                        "SELECT id FROM persons WHERE id=? AND archived=0", (d["person_id"],)
                    )
                ).fetchone()
                cat = await (
                    await c.execute(
                        "SELECT id FROM categories WHERE id=? AND archived=0", (d["category_id"],)
                    )
                ).fetchone()
                if not p or not cat:
                    raise NotFound()
                fields = await (
                    await c.execute(
                        "SELECT * FROM custom_fields WHERE category_id=? AND archived=0",
                        (d["category_id"],),
                    )
                ).fetchall()
                valid = {f["id"]: f for f in fields}
                if set(d["custom_values"]) - set(valid):
                    raise InvalidInput("unknown custom field")
                for f in fields:
                    val = d["custom_values"].get(f["id"])
                    if f["required"] and val is None:
                        raise InvalidInput(f"{f['name']} is required")
                    if val is not None:
                        _field_value(f, val)
                await c.execute(
                    "INSERT INTO records VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (
                        rid,
                        d["person_id"],
                        d["category_id"],
                        d["date"],
                        d["title"],
                        d["description"],
                        d["professional"],
                        d["location"],
                        now,
                        now,
                    ),
                )
                for i, ref in enumerate(d["references"]):
                    await c.execute(
                        "INSERT INTO record_references VALUES(?,?,?,?,?)",
                        (str(uuid.uuid4()), rid, ref["name"], ref["url"], i),
                    )
                for tag in d["tags"]:
                    await c.execute(
                        "INSERT OR IGNORE INTO tags VALUES(?,?,?)",
                        (str(uuid.uuid4()), tag, norm(tag)),
                    )
                    tr = await (
                        await c.execute("SELECT id FROM tags WHERE normalized_name=?", (norm(tag),))
                    ).fetchone()
                    await c.execute("INSERT INTO record_tags VALUES(?,?)", (rid, tr["id"]))
                for fid, val in d["custom_values"].items():
                    if val is not None:
                        await c.execute(
                            "INSERT INTO record_field_values VALUES(?,?,?)",
                            (rid, fid, json.dumps(val, ensure_ascii=False, allow_nan=False)),
                        )
                await c.commit()
            except Exception:
                await c.rollback()
                raise
        return await self.get_record(rid)

    async def update_record(self, rid, expected_updated_at, data, confirm_discard_values=False):
        """Replace a record aggregate if its optimistic version still matches."""
        d = validate_record(data)
        now = utcnow()
        c = self.db.conn
        async with self.db.lock:
            await c.execute("BEGIN IMMEDIATE")
            try:
                old = await (await c.execute("SELECT * FROM records WHERE id=?", (rid,))).fetchone()
                if not old:
                    raise NotFound()
                if old["updated_at"] != expected_updated_at:
                    raise Conflict()
                old_values = {
                    row["field_id"]
                    for row in await (await c.execute(
                        "SELECT field_id FROM record_field_values WHERE record_id=?", (rid,)
                    )).fetchall()
                }
                if old["category_id"] != d["category_id"] and old_values and not confirm_discard_values:
                    raise InvalidInput("confirm discarding incompatible field values")
                if not await (
                    await c.execute(
                        "SELECT 1 FROM persons WHERE id=? AND (archived=0 OR id=?)",
                        (d["person_id"], old["person_id"]),
                    )
                ).fetchone():
                    raise NotFound()
                if not await (
                    await c.execute(
                        "SELECT 1 FROM categories WHERE id=? AND (archived=0 OR id=?)",
                        (d["category_id"], old["category_id"]),
                    )
                ).fetchone():
                    raise NotFound()
                fields = await (
                    await c.execute(
                        "SELECT * FROM custom_fields WHERE category_id=?",
                        (d["category_id"],),
                    )
                ).fetchall()
                valid = {f["id"]: f for f in fields}
                if set(d["custom_values"]) - set(valid):
                    raise InvalidInput("unknown custom field")
                for field in fields:
                    value = d["custom_values"].get(field["id"])
                    if not field["archived"] and field["required"] and value is None and field["id"] in old_values:
                        raise InvalidInput(f"{field['name']} is required")
                    if value is not None:
                        _field_value(field, value)
                await c.execute(
                    "UPDATE records SET person_id=?,category_id=?,date=?,title=?,description=?,professional=?,location=?,updated_at=? WHERE id=?",
                    (
                        d["person_id"],
                        d["category_id"],
                        d["date"],
                        d["title"],
                        d["description"],
                        d["professional"],
                        d["location"],
                        now,
                        rid,
                    ),
                )
                await c.execute("DELETE FROM record_references WHERE record_id=?", (rid,))
                await c.execute("DELETE FROM record_tags WHERE record_id=?", (rid,))
                await c.execute("DELETE FROM record_field_values WHERE record_id=?", (rid,))
                for i, ref in enumerate(d["references"]):
                    await c.execute(
                        "INSERT INTO record_references VALUES(?,?,?,?,?)",
                        (str(uuid.uuid4()), rid, ref["name"], ref["url"], i),
                    )
                for tag in d["tags"]:
                    await c.execute(
                        "INSERT OR IGNORE INTO tags VALUES(?,?,?)",
                        (str(uuid.uuid4()), tag, norm(tag)),
                    )
                    tag_row = await (
                        await c.execute("SELECT id FROM tags WHERE normalized_name=?", (norm(tag),))
                    ).fetchone()
                    await c.execute("INSERT INTO record_tags VALUES(?,?)", (rid, tag_row["id"]))
                for field_id, value in d["custom_values"].items():
                    if value is not None:
                        await c.execute(
                            "INSERT INTO record_field_values VALUES(?,?,?)",
                            (rid, field_id, json.dumps(value, ensure_ascii=False, allow_nan=False)),
                        )
                await c.commit()
            except Exception:
                await c.rollback()
                raise
        return await self.get_record(rid)

    async def get_record(self, rid):
        async with self.db.lock:
            row = await (
                await self.db.conn.execute("SELECT * FROM records WHERE id=?", (rid,))
            ).fetchone()
            if not row:
                raise NotFound()
            out = dict(row)
            out["references"] = [
                dict(r)
                for r in await (
                    await self.db.conn.execute(
                        "SELECT name,url FROM record_references WHERE record_id=? ORDER BY sort_order",
                        (rid,),
                    )
                ).fetchall()
            ]
            out["tags"] = [
                r["name"]
                for r in await (
                    await self.db.conn.execute(
                        "SELECT t.name FROM tags t JOIN record_tags x ON t.id=x.tag_id WHERE x.record_id=? ORDER BY t.name",
                        (rid,),
                    )
                ).fetchall()
            ]
            out["custom_values"] = {
                r["field_id"]: json.loads(r["value_json"])
                for r in await (
                    await self.db.conn.execute(
                        "SELECT * FROM record_field_values WHERE record_id=?", (rid,)
                    )
                ).fetchall()
            }
            return out

    async def delete_record(self, rid):
        async with self.db.lock:
            cursor = await self.db.conn.execute("DELETE FROM records WHERE id=?", (rid,))
            await self.db.conn.commit()
            if not cursor.rowcount:
                raise NotFound()
        return {"success": True}

    async def list_records(self, filters):
        try:
            limit = min(max(int(filters.get("limit", 50)), 1), 200)
            offset = max(int(filters.get("offset", 0)), 0)
        except (ValueError, TypeError) as err:
            raise InvalidInput("invalid pagination") from err
        clauses = []
        args = []
        for key, col in [("person_id", "r.person_id"), ("category_id", "r.category_id")]:
            if filters.get(key):
                clauses.append(col + "=?")
                args.append(filters[key])
        if filters.get("tags"):
            tags = filters["tags"]
            if not isinstance(tags, list) or len(tags) > 20 or any(not isinstance(t, str) or len(t) > 80 for t in tags):
                raise InvalidInput("invalid tags filter")
            for tag in tags:
                clauses.append("EXISTS (SELECT 1 FROM record_tags rt JOIN tags t ON t.id=rt.tag_id WHERE rt.record_id=r.id AND t.normalized_name=?)")
                args.append(norm(tag))
        if not filters.get("include_archived_persons", False):
            clauses.append("EXISTS (SELECT 1 FROM persons p WHERE p.id=r.person_id AND p.archived=0)")
        for key, op in [("from", ">="), ("to", "<=")]:
            if filters.get(key):
                from datetime import date
                try:
                    date.fromisoformat(filters[key])
                except (ValueError, TypeError) as err:
                    raise InvalidInput("invalid date filter") from err
                clauses.append("r.date" + op + "?")
                args.append(filters[key])
        if filters.get("query"):
            q = (
                "%"
                + filters["query"]
                .casefold()
                .replace("!", "!!")
                .replace("%", "!%")
                .replace("_", "!_")
                + "%"
            )
            clauses.append(
                "(casefold(r.title) LIKE ? ESCAPE '!' OR casefold(coalesce(r.description,'')) LIKE ? ESCAPE '!' OR casefold(coalesce(r.professional,'')) LIKE ? ESCAPE '!' OR casefold(coalesce(r.location,'')) LIKE ? ESCAPE '!' OR EXISTS (SELECT 1 FROM record_tags rt JOIN tags t ON t.id=rt.tag_id WHERE rt.record_id=r.id AND t.normalized_name LIKE ? ESCAPE '!'))"
            )
            args.extend([q] * 5)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        async with self.db.lock:
            total = (
                await (
                    await self.db.conn.execute("SELECT count(*) FROM records r" + where, args)
                ).fetchone()
            )[0]
            rows = await (
                await self.db.conn.execute(
                    "SELECT r.id,r.person_id,r.category_id,r.date,r.title,r.created_at,r.updated_at FROM records r"
                    + where
                    + " ORDER BY r.date DESC,r.created_at DESC,r.id DESC LIMIT ? OFFSET ?",
                    args + [limit, offset],
                )
            ).fetchall()
        return {
            "items": [dict(row) for row in rows],
            "total": total,
            "next_offset": offset + limit if offset + limit < total else None,
        }

    async def chart(self, person_id, category_id, field_ids, start=None, end=None):
        if not isinstance(field_ids, list) or not 1 <= len(field_ids) <= 8 or any(not isinstance(fid, str) for fid in field_ids):
            raise InvalidInput("invalid chart fields")
        from datetime import date
        try:
            if start:
                date.fromisoformat(start)
            if end:
                date.fromisoformat(end)
        except (ValueError, TypeError) as err:
            raise InvalidInput("invalid chart period") from err
        async with self.db.lock:
            fields = await (await self.db.conn.execute(
                "SELECT id,name,unit,type FROM custom_fields WHERE category_id=? AND id IN (" + ",".join("?" for _ in field_ids) + ") AND chart_enabled=1 AND type IN ('integer','decimal')",
                (category_id, *field_ids),
            )).fetchall()
            if len(fields) != len(set(field_ids)) or len({f["unit"] for f in fields}) > 1:
                raise InvalidInput("fields must be numeric and use the same unit")
            clauses = ["r.person_id=?", "r.category_id=?", "v.field_id IN (" + ",".join("?" for _ in field_ids) + ")"]
            args = [person_id, category_id, *field_ids]
            if start:
                clauses.append("r.date>=?")
                args.append(start)
            if end:
                clauses.append("r.date<=?")
                args.append(end)
            rows = await (await self.db.conn.execute(
                "SELECT r.id,r.date,v.field_id,v.value_json FROM records r JOIN record_field_values v ON v.record_id=r.id WHERE " + " AND ".join(clauses) + " ORDER BY r.date,r.id LIMIT 1000",
                args,
            )).fetchall()
        series = {f["id"]: {"field_id": f["id"], "name": f["name"], "unit": f["unit"], "points": []} for f in fields}
        for row in rows:
            series[row["field_id"]]["points"].append({"date": row["date"], "record_id": row["id"], "value": json.loads(row["value_json"])})
        return {"series": [series[fid] for fid in field_ids]}


def _field_value(field, val):
    typ = field["type"]
    if typ in ("integer", "decimal"):
        import math

        if (
            isinstance(val, bool)
            or not isinstance(val, (int, float))
            or not math.isfinite(val)
            or (typ == "integer" and not isinstance(val, int))
        ):
            raise InvalidInput("invalid numeric field")
        config = json.loads(field["config_json"])
        if field["field_key"].endswith("_axis") and not 0 <= val <= 180:
            raise InvalidInput("axis must be 0–180")
        if field["field_key"] == "pupillary_distance" and val <= 0:
            raise InvalidInput("distance must be positive")
        if "min" in config and val < config["min"] or "max" in config and val > config["max"]:
            raise InvalidInput("numeric field out of range")
    elif typ in ("short_text", "long_text"):
        if not isinstance(val, str) or len(val) > (200 if typ == "short_text" else 20000):
            raise InvalidInput("invalid text field")
    elif typ == "boolean" and not isinstance(val, bool):
        raise InvalidInput("invalid boolean field")
    elif typ == "date":
        from datetime import date

        try:
            date.fromisoformat(val)
        except (ValueError, TypeError):
            raise InvalidInput("invalid field date")
    elif typ in ("single_select", "multi_select"):
        cfg = json.loads(field["config_json"])
        allowed = {o["id"] for o in cfg.get("options", [])}
        vals = [val] if typ == "single_select" else val
        if not isinstance(vals, list) or any(v not in allowed for v in vals):
            raise InvalidInput("invalid option")
