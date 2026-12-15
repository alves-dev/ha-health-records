"""Health Records integration lifecycle."""

from pathlib import Path


async def async_setup_entry(hass, entry):
    """Set up the single local database, panel, API, and sensor platform."""
    from homeassistant.components import panel_custom
    from homeassistant.components.http import StaticPathConfig
    from homeassistant.helpers import entity_registry as er
    from .const import DOMAIN, DB_PATH, PLATFORMS
    from .database import Database
    from .services import RecordsService
    from .coordinator import async_sync_persons

    db = Database(Path(hass.config.config_dir) / DB_PATH)
    await db.async_open()
    service = RecordsService(db)
    await async_sync_persons(hass, db)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {"db": db, "service": service}
    frontend_dir = Path(__file__).parent / "frontend"
    panel_js = frontend_dir / "health-records-panel.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig("/health_records", str(frontend_dir), False)]
    )
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path="health-records",
        webcomponent_name="health-records-panel-v2",
        sidebar_title="Health Records",
        sidebar_icon="mdi:heart-pulse",
        module_url=f"/health_records/health-records-panel.js?v={panel_js.stat().st_mtime_ns}",
        require_admin=True,
        trust_external=False,
    )
    if not hass.data.get(f"{DOMAIN}_ws_registered"):
        from .websocket import async_register

        async_register(hass)
        hass.data[f"{DOMAIN}_ws_registered"] = True

    async def refresh(event):
        entity_id = event.data.get("entity_id", "")
        old_entity_id = event.data.get("old_entity_id", "")
        if not entity_id.startswith("person.") and not old_entity_id.startswith("person."):
            return
        await async_sync_persons(hass, db)
        from .sensor import async_sync_sensor_entities
        data = hass.data[DOMAIN].get(entry.entry_id)
        if data and "sensor_entities" in data:
            await async_sync_sensor_entities(service, data)

    unsub = hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, refresh)
    entry.async_on_unload(unsub)
    async def refresh_state(event):
        if event.data.get("entity_id", "").startswith("person."):
            await async_sync_persons(hass, db)

    state_unsub = hass.bus.async_listen("state_changed", refresh_state)
    entry.async_on_unload(state_unsub)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    """Unload platforms and close the database without deleting its data."""
    from homeassistant.components.frontend import async_remove_panel
    from .const import DOMAIN, PLATFORMS

    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        async_remove_panel(hass, "health-records", warn_if_unknown=False)
        data = hass.data[DOMAIN].pop(entry.entry_id)
        await data["db"].close()
    return ok
