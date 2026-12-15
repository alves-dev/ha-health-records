"""Exercise catalog, charts, and backup with real temporary SQLite files."""

import asyncio
import copy
import pytest

from custom_components.health_records.backup import export_data, import_data, validate_backup
from custom_components.health_records.database import Database, utcnow
from custom_components.health_records.services import RecordsService
from custom_components.health_records.errors import InUse
from custom_components.health_records.validators import InvalidInput


def test_catalog_chart_and_backup(tmp_path):
    async def exercise():
        source = Database(tmp_path / "source.db")
        await source.async_open()
        service = RecordsService(source)
        category = await service.create_category({"name": "Teste", "icon": "mdi:test-tube"})
        field = await service.create_field(category["id"], {"field_key": "value", "name": "Valor", "type": "decimal", "unit": "mg", "chart_enabled": True})
        now = utcnow()
        async with source.lock:
            await source.conn.execute("INSERT INTO persons VALUES(?,?,?,?,0,?,?)", ("test-person", "ha-key", "person.test", "Teste", now, now))
            await source.conn.commit()
        record = await service.create_record({"person_id": "test-person", "category_id": category["id"], "date": "2026-01-01", "title": "Exame", "tags": ["rotina"], "references": [{"name": "Arquivo", "url": "https://example.com/file"}], "custom_values": {field["id"]: 0}})
        chart = await service.chart("test-person", category["id"], [field["id"]])
        assert chart["series"][0]["points"][0]["value"] == 0
        with pytest.raises(InUse):
            await service.delete_category(category["id"])
        envelope = await export_data(service)
        assert (await validate_backup(envelope))["counts"]["records"] == 1
        dangerous = copy.deepcopy(envelope)
        dangerous["data"]["record_references"][0]["url"] = "javascript:alert(1)"
        with pytest.raises(InvalidInput):
            await validate_backup(dangerous)
        destination = Database(tmp_path / "destination.db")
        await destination.async_open()
        await import_data(RecordsService(destination), envelope, "replace", True)
        conflict = copy.deepcopy(envelope)
        conflict["data"]["records"][0]["title"] = "Divergente"
        with pytest.raises(InvalidInput):
            await import_data(RecordsService(destination), conflict, "merge", True)
        assert (await RecordsService(destination).get_record(record["id"]))["references"][0]["url"] == "https://example.com/file"
        assert (await RecordsService(destination).get_record(record["id"]))["title"] == "Exame"
        assert (await service.list_tags())["items"][0]["name"] == "rotina"
        await destination.close()
        await source.close()

    asyncio.run(exercise())
