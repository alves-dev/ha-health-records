"""Admin-only WebSocket API."""

import probatio
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from .const import DOMAIN
from .services import Conflict, InvalidInput, NotFound

COMMAND_SCHEMAS = {
    "overview": {},
    "persons/list": {probatio.Optional("include_archived"): bool},
    "categories/list": {probatio.Optional("include_archived"): bool},
    "records/list": {
        probatio.Optional("person_id"): str,
        probatio.Optional("category_id"): str,
        probatio.Optional("from"): str,
        probatio.Optional("to"): str,
        probatio.Optional("query"): str,
        probatio.Optional("limit"): int,
        probatio.Optional("offset"): int,
    },
    "records/get": {"record_id": str},
    "records/create": {"record": dict},
    "records/update": {"record_id": str, "expected_updated_at": str, "record": dict},
    "records/delete": {"record_id": str, "confirm": bool},
    "backup/export": {},
}

COMMANDS = (
    "overview",
    "persons/list",
    "categories/list",
    "records/list",
    "records/get",
    "records/create",
    "records/delete",
    "records/update",
    "backup/export",
)


def async_register(hass: HomeAssistant):
    """Register commands once; authorization is checked on every request."""

    @callback
    def command_factory(name):
        @websocket_api.websocket_command(
            {"type": f"{DOMAIN}/{name}", "id": int, **COMMAND_SCHEMAS[name]}
        )
        @websocket_api.async_response
        async def handle(hass, connection, msg):
            if not connection.user.is_admin:
                connection.send_error(msg["id"], "unauthorized", "Administrator access required")
                return
            try:
                data = await dispatch(
                    name, hass.data[DOMAIN][next(iter(hass.data[DOMAIN]))]["service"], msg
                )
                connection.send_result(msg["id"], data)
            except InvalidInput as err:
                connection.send_error(msg["id"], "invalid_input", str(err))
            except Conflict:
                connection.send_error(msg["id"], "conflict", "Record changed; reload before saving")
            except NotFound:
                connection.send_error(msg["id"], "not_found", "Item not found")
            except Exception:
                connection.send_error(
                    msg["id"], "storage_error", "Operation could not be completed"
                )

        websocket_api.async_register_command(hass, handle)

    for name in COMMANDS:
        command_factory(name)


async def dispatch(name, svc, msg):
    if name == "persons/list":
        return {"items": await svc.persons(bool(msg.get("include_archived", False)))}
    if name == "categories/list":
        return {"items": await svc.categories(bool(msg.get("include_archived", False)))}
    if name == "records/list":
        return await svc.list_records(msg)
    if name == "records/get":
        return await svc.get_record(msg.get("record_id", ""))
    if name == "records/create":
        return await svc.create_record(msg.get("record", {}))
    if name == "records/update":
        return await svc.update_record(
            msg.get("record_id", ""), msg.get("expected_updated_at", ""), msg.get("record", {})
        )
    if name == "records/delete":
        if msg.get("confirm") is not True:
            raise InvalidInput("explicit confirmation required")
        async with svc.db.lock:
            cur = await svc.db.conn.execute(
                "DELETE FROM records WHERE id=?", (msg.get("record_id", ""),)
            )
            await svc.db.conn.commit()
            if not cur.rowcount:
                raise NotFound()
        return {"success": True}
    if name == "overview":
        people = await svc.persons()
        cats = await svc.categories()
        records = await svc.list_records({"limit": 10})
        return {
            "persons": people,
            "categories": cats,
            "recent": records["items"],
            "total": records["total"],
        }
    if name == "backup/export":
        return await export_data(svc)
    raise InvalidInput("unsupported command")


async def export_data(svc):
    async with svc.db.lock:
        c = svc.db.conn
        tables = (
            "persons",
            "categories",
            "custom_fields",
            "records",
            "record_references",
            "record_field_values",
            "tags",
            "record_tags",
        )
        data = {
            t: [dict(r) for r in await (await c.execute(f"SELECT * FROM {t}")).fetchall()]
            for t in tables
        }
    from datetime import datetime, timezone

    return {
        "schema_version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "data": data,
    }
