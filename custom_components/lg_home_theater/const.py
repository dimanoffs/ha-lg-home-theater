"""Constants for LG Home Theater."""
DOMAIN = "lg_home_theater"
PORT = 9741
KEY_POWER = 0x01
KEY_VOLUME_UP = 0x18
KEY_VOLUME_DOWN = 0x19

# Candidates from LG UDAP 2.0 Annex A and observed identical LG soundbar
# UDP framing. None of these commands has yet been verified on BH7530TB.
TEST_KEYS = {
    "mute": (26, "mdi:volume-mute"),
    "input_next": (77, "mdi:swap-horizontal"),
    "input_menu": (47, "mdi:video-input-hdmi"),
    "home": (21, "mdi:home"),
    "menu": (22, "mdi:menu"),
    "back": (23, "mdi:keyboard-return"),
    "up": (12, "mdi:chevron-up"),
    "down": (13, "mdi:chevron-down"),
    "left": (14, "mdi:chevron-left"),
    "right": (15, "mdi:chevron-right"),
    "ok": (20, "mdi:check"),
    "play": (33, "mdi:play"),
    "pause": (34, "mdi:pause"),
    "stop": (35, "mdi:stop"),
    "next": (38, "mdi:skip-next"),
    "previous": (39, "mdi:skip-previous"),
    "fast_forward": (36, "mdi:fast-forward"),
    "rewind": (37, "mdi:rewind"),
    "repeat": (42, "mdi:repeat"),
    "subtitle": (49, "mdi:subtitles"),
    "blue": (29, "mdi:circle"),
    "green": (30, "mdi:circle"),
    "red": (31, "mdi:circle"),
    "yellow": (32, "mdi:circle"),
}
