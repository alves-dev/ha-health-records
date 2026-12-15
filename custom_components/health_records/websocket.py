"""Admin-only WebSocket API."""

import probatio
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from .const import DOMAIN
from .services import InvalidInput
from .errors import Conflict, InUse, NotFound
from .backup import export_data, validate_backup, import_data

COMMAND_SCHEMAS = {
    "overview": {},
    "persons/list": {probatio.Optional("include_archived"): bool},
    "categories/list": {probatio.Optional("include_archived"): bool},
    "categories/create": {"data": dict},
    "categories/update": {"category_id": str, "expected_updated_at": str, "data": dict},
    "categories/delete": {"category_id": str},
    "fields/list": {"category_id": str, probatio.Optional("include_archived"): bool},
    "fields/create": {"category_id": str, "data": dict},
    "fields/update": {"field_id": str, "expected_updated_at": str, "data": dict},
    "fields/delete": {"field_id": str},
    "tags/list": {probatio.Optional("query"): str},
    "tags/update": {"tag_id": str, "name": str},
    "tags/delete": {"tag_id": str, "confirm_unlink": bool},
    "records/list": {
        probatio.Optional("person_id"): str,
        probatio.Optional("category_id"): str,
        probatio.Optional("from"): str,
        probatio.Optional("to"): str,
        probatio.Optional("query"): str,
        probatio.Optional("tags"): list,
        probatio.Optional("include_archived_persons"): bool,
        probatio.Optional("limit"): int,
        probatio.Optional("offset"): int,
    },
    "records/get": {"record_id": str},
    "records/create": {"record": dict},
    "records/update": {"record_id": str, "expected_updated_at": str, "record": dict, probatio.Optional("confirm_discard_values"): bool},
    "records/delete": {"record_id": str, "confirm": bool},
    "charts/query": {"person_id": str, "category_id": str, "field_ids": list, probatio.Optional("from"): str, probatio.Optional("to"): str},
    "backup/export": {},
    "backup/validate": {"envelope": dict},
    "backup/import": {"envelope": dict, "mode": str, "confirm": bool},
}

COMMANDS = (
    "overview",
    "persons/list",
    "categories/list",
    "categories/create",
    "categories/update",
    "categories/delete",
    "fields/list",
    "fields/create",
    "fields/update",
    "fields/delete",
    "tags/list",
    "tags/update",
    "tags/delete",
    "records/list",
    "records/get",
    "records/create",
    "records/delete",
    "records/update",
    "charts/query",
    "backup/export",
    "backup/validate",
    "backup/import",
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
                if name == "backup/import":
                    from .coordinator import async_sync_persons
                    from .sensor import async_sync_sensor_entities

                    entry_data = next(iter(hass.data[DOMAIN].values()))
                    await async_sync_persons(hass, entry_data["db"])
                    if "sensor_entities" in entry_data:
                        await async_sync_sensor_entities(entry_data["service"], entry_data)
                if name in {"records/create", "records/update", "records/delete", "backup/import"}:
                    async_dispatcher_send(hass, f"{DOMAIN}_records_changed")
                connection.send_result(msg["id"], data)
            except InvalidInput as err:
                connection.send_error(msg["id"], "invalid_input", str(err))
            except Conflict:
                connection.send_error(msg["id"], "conflict", "Record changed; reload before saving")
            except NotFound:
                connection.send_error(msg["id"], "not_found", "Item not found")
            except InUse:
                connection.send_error(msg["id"], "in_use", "Item is in use")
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
    if name == "categories/create":
        return await svc.create_category(msg["data"])
    if name == "categories/update":
        return await svc.update_category(msg["category_id"], msg["expected_updated_at"], msg["data"])
    if name == "categories/delete":
        return await svc.delete_category(msg["category_id"])
    if name == "fields/list":
        return {"items": await svc.fields(msg["category_id"], bool(msg.get("include_archived", False)))}
    if name == "fields/create":
        return await svc.create_field(msg["category_id"], msg["data"])
    if name == "fields/update":
        return await svc.update_field(msg["field_id"], msg["expected_updated_at"], msg["data"])
    if name == "fields/delete":
        return await svc.delete_field(msg["field_id"])
    if name == "tags/list":
        return await svc.list_tags(msg.get("query", ""))
    if name == "tags/update":
        return await svc.update_tag(msg["tag_id"], msg["name"])
    if name == "tags/delete":
        return await svc.delete_tag(msg["tag_id"], msg["confirm_unlink"])
    if name == "records/list":
        return await svc.list_records(msg)
    if name == "charts/query":
        return await svc.chart(msg["person_id"], msg["category_id"], msg["field_ids"], msg.get("from"), msg.get("to"))
    if name == "records/get":
        return await svc.get_record(msg.get("record_id", ""))
    if name == "records/create":
        return await svc.create_record(msg.get("record", {}))
    if name == "records/update":
        return await svc.update_record(
            msg.get("record_id", ""), msg.get("expected_updated_at", ""), msg.get("record", {}), msg.get("confirm_discard_values", False)
        )
    if name == "records/delete":
        if msg.get("confirm") is not True:
            raise InvalidInput("explicit confirmation required")
        return await svc.delete_record(msg["record_id"])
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
    if name == "backup/validate":
        return await validate_backup(msg["envelope"])
    if name == "backup/import":
        return await import_data(svc, msg["envelope"], msg["mode"], msg["confirm"])
    raise InvalidInput("unsupported command")
