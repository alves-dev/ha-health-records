"""SQLite initialization and record transaction tests."""

import asyncio
from pathlib import Path

from custom_components.health_records.database import Database
from custom_components.health_records.services import RecordsService


def test_database_seeds_once_and_persists_records(tmp_path: Path):
    async def exercise():
        db = Database(tmp_path / "health_records.db")
        await db.async_open()
        service = RecordsService(db)
        person_id = "person-uuid"
        category = next(c for c in await service.categories() if c["name"] == "Oftalmologia")
        async with db.lock:
            await db.conn.execute(
                "INSERT INTO persons VALUES(?,?,?,?,0,?,?)",
                (person_id, "stable-person-key", "person.demo", "Demo", "now", "now"),
            )
            await db.conn.commit()
        record = await service.create_record(
            {
                "person_id": person_id,
                "category_id": category["id"],
                "date": "2026-01-01",
                "title": "Visita",
                "references": [{"name": "Receita", "url": "https://example.com"}],
                "custom_values": {
                    field["id"]: -1.25
                    for field in await _fields(db, category["id"])
                    if field["field_key"] == "od_sphere"
                },
            }
        )
        assert record["title"] == "Visita"
        assert record["custom_values"]
        assert (await service.list_records({"query": "VISITA", "limit": 50}))["total"] == 1
        updated = await service.update_record(
            record["id"],
            record["updated_at"],
            {
                "person_id": person_id,
                "category_id": category["id"],
                "date": "2026-01-01",
                "title": "Consulta atualizada",
                "references": [{"name": "Receita", "url": "https://example.com"}],
                "custom_values": record["custom_values"],
            },
        )
        assert updated["title"] == "Consulta atualizada"
        assert (await service.list_records({"query": "consulta ATUALIZADA"}))["total"] == 1
        await db.close()

        reopened = Database(tmp_path / "health_records.db")
        await reopened.async_open()
        assert len(await RecordsService(reopened).categories()) == 8
        assert (await RecordsService(reopened).get_record(record["id"]))["references"][0][
            "url"
        ] == "https://example.com"
        await RecordsService(reopened).delete_record(record["id"])
        assert (await RecordsService(reopened).list_records({}))["total"] == 0
        async with reopened.lock:
            remaining = await (
                await reopened.conn.execute(
                    "SELECT count(*) FROM record_references WHERE record_id=?", (record["id"],)
                )
            ).fetchone()
        assert remaining[0] == 0
        await reopened.close()

    asyncio.run(exercise())


async def _fields(db, category_id):
    async with db.lock:
        return [
            dict(row)
            for row in await (
                await db.conn.execute(
                    "SELECT * FROM custom_fields WHERE category_id=?", (category_id,)
                )
            ).fetchall()
        ]
