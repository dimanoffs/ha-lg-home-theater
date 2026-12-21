"""Independent, stateless test keys. No assumed mute, input or playback state."""
from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import LGError
from .const import DOMAIN, KEY_POWER, TEST_KEYS


async def async_setup_entry(hass, entry, async_add_entities):
    """Expose candidates individually for a single manual test pass."""
    async_add_entities(
        LGKeyButton(entry, name, key, icon)
        for name, (key, icon) in {**TEST_KEYS, "power_off": (KEY_POWER, "mdi:power")}.items()
    )


class LGKeyButton(CoordinatorEntity, ButtonEntity):
    """Send one candidate key without claiming it was executed."""

    _attr_has_entity_name = True

    def __init__(self, entry, name, key, icon):
        super().__init__(entry.runtime_data)
        self._key = key
        self._attr_translation_key = name
        self._attr_icon = icon
        self._attr_unique_id = f"{entry.entry_id}_{name}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="LG",
            name=entry.title,
        )

    async def async_press(self):
        try:
            await self.coordinator.client.send_key(self._key)
        except LGError as exc:
            raise HomeAssistantError(str(exc)) from exc
