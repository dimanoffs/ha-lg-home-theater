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
            update_interval=timedelta(seconds=10),
        )
        self.client = client
        self.capabilities = None

    async def _async_update_data(self):
        try:
            if self.capabilities is None:
                self.capabilities = await self.client.capabilities()
            try:
                status = await self.client.status()
            except LGError:
                # Old devices may not implement syncStatus; preserve reachability.
                self.capabilities = await self.client.capabilities()
                status = None
            return {"capabilities": self.capabilities, "status": status}
        except LGError as exc:
            self.capabilities = None
            raise UpdateFailed(str(exc)) from exc
