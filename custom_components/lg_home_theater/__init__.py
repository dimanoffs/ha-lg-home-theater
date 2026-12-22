"""LG Home Theater integration."""
import asyncio

from homeassistant.const import Platform
from .const import DOMAIN

PLATFORMS = [Platform.MEDIA_PLAYER, Platform.BUTTON]


def get_lock(hass):
    """Share local UDP port across all config entries."""
    return hass.data.setdefault(DOMAIN, {}).setdefault("udp_lock", asyncio.Lock())


async def async_setup_entry(hass, entry):
    """Set up a device from a config entry."""
    from .coordinator import LGCoordinator
    from .api import LGClient
    from .registry import ensure_registry_entries

    ensure_registry_entries(hass, entry)

    client = LGClient(entry.data["host"], get_lock(hass))
    coordinator = LGCoordinator(hass, entry, client)
    # An already configured receiver can be offline in standby. Load the
    # platforms anyway; coordinator listeners will resume polling normally.
    await coordinator.async_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    """Unload device platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(hass, entry):
    """Apply the one-time ID migration before loading entities."""
    if entry.version > 2:
        return False
    if entry.version == 1:
        from .registry import migrate_registry

        migrate_registry(hass, entry)
        hass.config_entries.async_update_entry(entry, version=2)
    return True
