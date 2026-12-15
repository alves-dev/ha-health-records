"""Privacy-conscious per-person aggregate sensors."""

from datetime import date
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    svc = hass.data[DOMAIN][entry.entry_id]["service"]
    data = hass.data[DOMAIN][entry.entry_id]
    data["sensor_entities"] = {}
    data["add_sensor_entities"] = async_add_entities
    await async_sync_sensor_entities(svc, data)


async def async_sync_sensor_entities(svc, data):
    """Add new persons and remove archived persons without changing unique IDs."""
    people = {p["id"]: p for p in await svc.persons()}
    known = data["sensor_entities"]
    for person_id in set(known) - set(people):
        for entity in known.pop(person_id):
            await entity.async_remove()
    for person_id, person in people.items():
        if person_id not in known:
            entities = [HealthRecordSensor(svc, person, kind) for kind in ("total", "last")]
            known[person_id] = entities
            data["add_sensor_entities"](entities, True)


class HealthRecordSensor(SensorEntity):
    _attr_entity_registry_enabled_default = False
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, svc, person, kind):
        self.svc = svc
        self.person = person
        self.kind = kind
        self._value = None
        self._attr_unique_id = f"{person['id']}_{kind}"
        self._attr_name = "Total de registros" if kind == "total" else "Último registro"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, person["id"])}, name=person["name"], manufacturer="Health Records"
        )
        if kind == "last":
            self._attr_device_class = SensorDeviceClass.DATE

    @property
    def native_value(self):
        return self._value

    async def async_added_to_hass(self):
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                f"{DOMAIN}_records_changed",
                lambda: self.schedule_update_ha_state(True),
            )
        )

    async def async_update(self):
        async with self.svc.db.lock:
            if self.kind == "total":
                row = await (
                    await self.svc.db.conn.execute(
                        "SELECT count(*) n FROM records WHERE person_id=?", (self.person["id"],)
                    )
                ).fetchone()
                self._value = row["n"]
            else:
                row = await (
                    await self.svc.db.conn.execute(
                        "SELECT max(date) d FROM records WHERE person_id=?", (self.person["id"],)
                    )
                ).fetchone()
                self._value = date.fromisoformat(row["d"]) if row["d"] else None
