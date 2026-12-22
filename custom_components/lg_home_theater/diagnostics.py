"""Redacted diagnostics."""
from .const import REMOTE_KEYS


async def async_get_config_entry_diagnostics(hass, entry):
    """No network addresses, raw packets, or unique identifiers."""
    coordinator = entry.runtime_data
    return {
        "protocol": "LG AV Remote UDP",
        "port": 9741,
        "reachable": coordinator.last_update_success,
        "capabilities": coordinator.capabilities,
        "status_supported": bool((coordinator.data or {}).get("status")),
        "mode": ((coordinator.data or {}).get("status") or {}).get("mode"),
        "absolute_volume_supported": False,
        "power_off_supported": True,
        "power_on_supported": False,
        "remote_keys": {name: key for name, (key, _) in REMOTE_KEYS.items()},
        "experimental_keys": {"playback_subtitle": REMOTE_KEYS["playback_subtitle"][0]},
    }
