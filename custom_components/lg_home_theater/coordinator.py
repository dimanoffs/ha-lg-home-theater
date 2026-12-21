"""Poll the remote service for availability and capabilities."""
from datetime import timedelta
import logging

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .api import LGError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class LGCoordinator(DataUpdateCoordinator):
    """Poll without fabricating a volume or power state."""

    def __init__(self, hass, entry, client):
        super().__init__(
            hass, _LOGGER, name=DOMAIN, config_entry=entry,
            update_interval=timedelta(seconds=30),
        )
        self.client = client

    async def _async_update_data(self):
        try:
            return await self.client.capabilities()
        except LGError as exc:
            raise UpdateFailed(str(exc)) from exc
