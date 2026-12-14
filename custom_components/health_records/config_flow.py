"""Config flow for Health Records."""

import voluptuous as vol
from homeassistant import config_entries
from .const import DOMAIN


class HealthRecordsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Single-instance setup; no credentials are required."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Create the one integration entry."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="Health Records", data={})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))
