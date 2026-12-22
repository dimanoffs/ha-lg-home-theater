"""LG receiver media player with observed state and indexed media navigation."""
import asyncio
from datetime import datetime, timezone

from homeassistant.components.media_player import (
    BrowseError, BrowseMedia, MediaClass, MediaType, MediaPlayerDeviceClass,
    MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import LGError, listing_actions, listing_token
from .const import DOMAIN, KEY_POWER, KEY_VOLUME_UP, KEY_VOLUME_DOWN, REMOTE_KEYS


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([LGMediaPlayer(entry)])


class LGMediaPlayer(CoordinatorEntity, MediaPlayerEntity):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.RECEIVER
    _attr_supported_features = (
        MediaPlayerEntityFeature.VOLUME_STEP | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.PLAY | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.STOP | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
        | MediaPlayerEntityFeature.BROWSE_MEDIA | MediaPlayerEntityFeature.PLAY_MEDIA
    )

    def __init__(self, entry):
        super().__init__(entry.runtime_data)
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, manufacturer="LG", name=entry.title,
        )
        self._position_updated_at = datetime.now(timezone.utc)

    @property
    def _status(self):
        if not self.coordinator.last_update_success:
            return {}
        return (self.coordinator.data or {}).get("status") or {}

    @property
    def state(self):
        if not self.coordinator.last_update_success:
            return None
        return {"playing": MediaPlayerState.PLAYING, "paused": MediaPlayerState.PAUSED}.get(
            self._status.get("playback_state"), MediaPlayerState.ON)

    @property
    def extra_state_attributes(self):
        st = self._status
        keys = {"mode": "lg_mode", "freq": "radio_frequency", "band": "radio_band",
                "preset": "radio_preset", "stereo": "radio_stereo", "station": "radio_station"}
        return {out: st[k] for k, out in keys.items() if st.get(k)}

    @property
    def media_title(self):
        st = self._status
        if st.get("mode") == "radio":
            return st.get("station") or " ".join(filter(None, (st.get("band"), st.get("freq")))) or None
        if st.get("mode") == "playback":
            return st.get("title") or st.get("now") or None
        return None

    @property
    def media_artist(self):
        return self._status.get("artist") or None

    @property
    def media_album_name(self):
        return self._status.get("album") or None

    @property
    def media_content_type(self):
        st = self._status
        if st.get("mode") == "radio":
            return MediaType.CHANNEL
        if st.get("mode") == "playback":
            return {"MUSIC": MediaType.MUSIC, "MOVIE": MediaType.MOVIE}.get(st.get("mediaType"))
        return None

    @property
    def media_duration(self):
        return self._status.get("totalTime") if self._status.get("mode") == "playback" else None

    @property
    def media_position(self):
        st = self._status
        # initTime is not a verified live position. Use observed playback events only.
        return st.get("position") if st.get("mode") == "playback" else None

    @property
    def media_position_updated_at(self):
        return self._position_updated_at if self.media_position is not None else None

    def _handle_coordinator_update(self):
        self._position_updated_at = datetime.now(timezone.utc)
        super()._handle_coordinator_update()

    async def _key(self, key, refresh=False):
        try:
            await self.coordinator.client.send_key(key)
        except LGError as exc:
            raise HomeAssistantError(str(exc)) from exc
        if refresh:
            await self.coordinator.async_request_refresh()

    async def async_volume_up(self):
        await self._key(KEY_VOLUME_UP)

    async def async_volume_down(self):
        await self._key(KEY_VOLUME_DOWN)

    async def async_turn_off(self):
        await self._key(KEY_POWER, True)

    async def async_media_play(self):
        await self._key(REMOTE_KEYS["playback_play"][0], True)

    async def async_media_pause(self):
        await self._key(REMOTE_KEYS["playback_pause"][0], True)

    async def async_media_stop(self):
        await self._key(REMOTE_KEYS["playback_stop"][0], True)

    async def async_media_next_track(self):
        key = "playback_next_track" if self._status.get("mediaType") == "MUSIC" and self._status.get("mode") == "playback" else "playback_next_alternative"
        await self._key(REMOTE_KEYS[key][0], True)

    async def async_media_previous_track(self):
        key = "playback_previous_track" if self._status.get("mediaType") == "MUSIC" and self._status.get("mode") == "playback" else "playback_previous_alternative"
        await self._key(REMOTE_KEYS[key][0], True)

    @staticmethod
    def _decode_id(media_id):
        try:
            prefix, token, action, index = media_id.split(":")
            if prefix != "lg" or len(token) != 24:
                raise ValueError
            return token, int(action), int(index)
        except (ValueError, AttributeError) as exc:
            raise BrowseError("Invalid LG media item; reopen the browser") from exc

    async def async_browse_media(self, media_content_type=None, media_content_id=None):
        client = self.coordinator.client
        try:
            if media_content_id == "lg:home":
                await client.send_key(REMOTE_KEYS["navigation_home"][0])
                # Explicit user request to open the physical receiver menu.
                await asyncio.sleep(0.7)
                status = await client.status()
            elif media_content_id in (None, "lg:current"):
                status = await client.status()
            else:
                token, action, index = self._decode_id(media_content_id)
                if action == 7:
                    raise BrowseError("This item is playable, not a folder")
                status = await client.navigate(token, action, index)
        except LGError as exc:
            raise BrowseError(str(exc)) from exc
        children = []
        token = listing_token(status)
        for item in listing_actions(status):
            playable = item["action"] == 7
            media_class = {"MUSIC": MediaClass.TRACK, "MOVIE": MediaClass.MOVIE}.get(
                item["type"], MediaClass.DIRECTORY) if playable else MediaClass.DIRECTORY
            media_type = {"MUSIC": MediaType.MUSIC, "MOVIE": MediaType.MOVIE}.get(
                item["type"], "directory") if playable else "directory"
            children.append(BrowseMedia(
                title=item["name"] or item["type"], media_class=media_class,
                media_content_type=media_type,
                media_content_id=f'lg:{token}:{item["action"]}:{item["index"]}',
                can_play=playable, can_expand=not playable,
            ))
        children.append(BrowseMedia(
            title="Home / SmartShare", media_class=MediaClass.DIRECTORY,
            media_content_type="directory", media_content_id="lg:home",
            can_play=False, can_expand=True,
        ))
        return BrowseMedia(
            title="LG / " + (status.get("mode") or "Current menu"),
            media_class=MediaClass.DIRECTORY, media_content_type="directory",
            media_content_id="lg:current", can_play=False, can_expand=True,
            children=children,
        )

    async def async_play_media(self, media_type, media_id, **kwargs):
        token, action, index = self._decode_id(media_id)
        if action != 7:
            raise HomeAssistantError("Only files from the current LG media menu are supported")
        if kwargs.get("enqueue") not in (None, "play", "replace"):
            raise HomeAssistantError("LG queue modes are not supported")
        try:
            await self.coordinator.client.navigate(token, action, index)
        except LGError as exc:
            raise HomeAssistantError(str(exc)) from exc
        await self.coordinator.async_request_refresh()
