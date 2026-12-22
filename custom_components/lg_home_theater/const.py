"""Constants for LG Home Theater."""
DOMAIN = "lg_home_theater"
PORT = 9741
KEY_POWER = 0x01
KEY_VOLUME_UP = 0x18
KEY_VOLUME_DOWN = 0x19

# Existing mappings tested on BH7530TB, except subtitle (UDAP candidate).
# Color keys and added keys are confirmed by LG AV Remote packet captures.
REMOTE_KEYS = {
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
    # Captured LG AV Remote commands (BH7530TB).
    "clear": (64, "mdi:backspace-outline"),
    "speaker_level": (107, "mdi:speaker-multiple"),
    "sound_effect": (106, "mdi:equalizer"),
    "sound_3d": (87, "mdi:surround-sound"),
    "title_popup": (63, "mdi:menu-open"),
    "disc_menu": (66, "mdi:disc"),
    "digit_0": (2, "mdi:numeric-0-box-outline"),
    "digit_1": (3, "mdi:numeric-1-box-outline"),
    "digit_2": (4, "mdi:numeric-2-box-outline"),
    "digit_3": (5, "mdi:numeric-3-box-outline"),
    "digit_4": (6, "mdi:numeric-4-box-outline"),
    "digit_5": (7, "mdi:numeric-5-box-outline"),
    "digit_6": (8, "mdi:numeric-6-box-outline"),
    "digit_7": (9, "mdi:numeric-7-box-outline"),
    "digit_8": (10, "mdi:numeric-8-box-outline"),
    "digit_9": (11, "mdi:numeric-9-box-outline"),
    # Additional commands captured from the official LG AV Remote app.
    "function": (108, "mdi:video-input-hdmi"),
    "info_menu": (45, "mdi:information-outline"),
    "track_next": (53, "mdi:skip-next"),
    "track_previous": (54, "mdi:skip-previous"),
}
