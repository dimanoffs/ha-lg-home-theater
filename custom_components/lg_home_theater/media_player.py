"""Media player exposing verified relative volume and power-off commands."""
from homeassistant.components.media_player import (
    MediaPlayerDeviceClass, MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import LGError
from .const import DOMAIN, KEY_POWER, KEY_VOLUME_UP, KEY_VOLUME_DOWN


async def async_setup_entry(hass, entry, async_add_entities):
    """Add the local media player."""
    async_add_entities([LGMediaPlayer(entry)])


class LGMediaPlayer(CoordinatorEntity, MediaPlayerEntity):
    """A reachable LG remote service with relative volume controls."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.RECEIVER
    _attr_supported_features = (MediaPlayerEntityFeature.VOLUME_STEP | MediaPlayerEntityFeature.TURN_OFF)

    def __init__(self, entry):
        super().__init__(entry.runtime_data)
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="LG",
            name=entry.title,
        )

    @property
    def state(self):
        # A reply confirms the remote service is reachable, not playback status.
        return MediaPlayerState.ON if self.coordinator.last_update_success else None

    async def _key(self, key):
        try:
            await self.coordinator.client.send_key(key)
        except LGError as exc:
            raise HomeAssistantError(str(exc)) from exc

    async def async_volume_up(self):
        await self._key(KEY_VOLUME_UP)

    async def async_volume_down(self):
        await self._key(KEY_VOLUME_DOWN)

    async def async_turn_off(self):
        await self._key(KEY_POWER)
