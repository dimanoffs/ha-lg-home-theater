"""Redacted diagnostics."""
from .const import TEST_KEYS


async def async_get_config_entry_diagnostics(hass, entry):
    """No network addresses, raw packets, or unique identifiers."""
    coordinator = entry.runtime_data
    return {
        "protocol": "LG AV Remote UDP",
        "port": 9741,
        "reachable": coordinator.last_update_success,
        "capabilities": coordinator.data,
        "absolute_volume_supported": False,
        "power_off_supported": True,
        "power_on_supported": False,
        "experimental_keys": {name: key for name, (key, _) in TEST_KEYS.items()},
    }
