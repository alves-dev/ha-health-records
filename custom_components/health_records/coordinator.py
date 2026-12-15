"""Synchronize Home Assistant person identities with local profiles."""

from __future__ import annotations
import uuid
from homeassistant.helpers import entity_registry as er
from .database import utcnow


async def async_sync_persons(hass, db):
    registry = er.async_get(hass)
    current = {}
    async with db.lock:
        existing = {
            row["ha_person_key"]: row["name"]
            for row in await (await db.conn.execute("SELECT ha_person_key,name FROM persons")).fetchall()
        }
        for ent in registry.entities.values():
            if ent.domain != "person" or ent.disabled:
                continue
            state = hass.states.get(ent.entity_id)
            current[ent.unique_id] = (
                ent.entity_id,
                state.name if state else existing.get(ent.unique_id, ent.name or ent.entity_id),
            )
        now = utcnow()
        for key, (entity_id, name) in current.items():
            await db.conn.execute(
                "INSERT INTO persons(id,ha_person_key,entity_id,name,archived,created_at,updated_at) VALUES(?,?,?,?,0,?,?) ON CONFLICT(ha_person_key) DO UPDATE SET entity_id=excluded.entity_id,name=excluded.name,archived=0,updated_at=excluded.updated_at",
                (str(uuid.uuid4()), key, entity_id, name, now, now),
            )
        rows = await (
            await db.conn.execute("SELECT ha_person_key FROM persons WHERE archived=0")
        ).fetchall()
        for row in rows:
            if row["ha_person_key"] not in current:
                await db.conn.execute(
                    "UPDATE persons SET archived=1,updated_at=? WHERE ha_person_key=?",
                    (now, row["ha_person_key"]),
                )
        await db.conn.commit()
