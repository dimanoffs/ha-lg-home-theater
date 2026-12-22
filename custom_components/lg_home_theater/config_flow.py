"""UI config flow."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME

from . import get_lock
from .api import LGClient, LGError
from .const import DOMAIN
from .host import normalize_host


class LGConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a local IPv4 address or hostname."""

    VERSION = 1

    async def _host_in_use(self, client, exclude_entry_id=None):
        """Detect aliases of an already configured, currently resolvable address."""
        address = await client.resolve_host()
        for other in self.hass.config_entries.async_entries(DOMAIN):
            if other.entry_id == exclude_entry_id:
                continue
            other_host = other.data.get(CONF_HOST)
            if other_host == client.host:
                return True
            try:
                other_address = await LGClient(other_host, get_lock(self.hass)).resolve_host()
            except LGError:
                continue
            if other_address == address:
                return True
        return False

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                host = normalize_host(user_input[CONF_HOST])
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            else:
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
                try:
                    client = LGClient(host, get_lock(self.hass))
                    if await self._host_in_use(client):
                        return self.async_abort(reason="already_configured")
                    await client.capabilities()
                except LGError:
                    errors["base"] = "cannot_connect"
                else:
                    name = user_input[CONF_NAME].strip() or "LG Home Theater"
                    return self.async_create_entry(
                        title=name, data={CONF_HOST: host, CONF_NAME: name}
                    )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, "")): str,
                vol.Required(CONF_NAME, default=(user_input or {}).get(CONF_NAME, "LG Home Theater")): str,
            }),
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input=None):
        """Update the address of the same receiver without replacing entities."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            try:
                host = normalize_host(user_input[CONF_HOST])
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            else:
                if any(other.entry_id != entry.entry_id and other.data.get(CONF_HOST) == host
                       for other in self.hass.config_entries.async_entries(DOMAIN)):
                    return self.async_abort(reason="already_configured")
                try:
                    client = LGClient(host, get_lock(self.hass))
                    if await self._host_in_use(client, entry.entry_id):
                        return self.async_abort(reason="already_configured")
                    await client.capabilities()
                except LGError:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_update_reload_and_abort(
                        entry, unique_id=host, data_updates={CONF_HOST: host}
                    )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, entry.data[CONF_HOST])): str,
            }),
            errors=errors,
        )
