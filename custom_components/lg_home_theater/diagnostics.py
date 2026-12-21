"""Redacted diagnostics."""
async def async_get_config_entry_diagnostics(hass, entry):
    """No network addresses, raw packets, or unique identifiers."""
    coordinator = entry.runtime_data
    return {
        "protocol": "LG AV Remote UDP",
        "port": 9741,
        "reachable": coordinator.last_update_success,
        "capabilities": coordinator.data,
        "absolute_volume_supported": False,
        "power_control_supported": False,
    }
