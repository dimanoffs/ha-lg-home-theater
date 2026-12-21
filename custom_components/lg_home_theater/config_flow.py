"""UI config flow."""
import ipaddress

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME

from . import get_lock
from .api import LGClient, LGError
from .const import DOMAIN


class LGConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a local IPv4 device."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                address = ipaddress.IPv4Address(user_input[CONF_HOST].strip())
                if address.is_multicast or address.is_unspecified or address.is_loopback or address.is_reserved:
                    raise ValueError
                host = str(address)
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            else:
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
                try:
                    await LGClient(host, get_lock(self.hass)).capabilities()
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
