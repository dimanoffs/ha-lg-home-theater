# LG Home Theater for Home Assistant

<img src="custom_components/lg_home_theater/brand/icon.png" alt="LG Home Theater integration icon" width="96" height="96">

[![Install via Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=dimanoffs&repository=ha-lg-home-theater&category=integration)

[Русская документация](README.ru.md) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/dimanoffs/ha-lg-home-theater/issues/new/choose)

Experimental local integration for legacy LG AV Remote-compatible receivers. Not an official LG product.

**Status:** 0.1.0-beta.7. Earlier remote buttons were tested on LG BH7530TB. Newly captured commands, status polling and SmartShare browsing are based on LG AV Remote network observations and automated tests, not yet tested end-to-end in HA. Subtitle remains experimental.

## Features
- Relative volume up/down and power off via media player, plus a separate power-off button.
- 44 remote command buttons (grouped by function; stable English entity IDs): mute, FUNCTION (cycle source), OPTICAL / TV SOUND (toggle), navigation, playback, repeat, color keys, digits 0–9, Clear, speaker level, sound effect, 3D sound, title/pop-up, disc menu and experimental subtitle.
- Reachability and device capabilities via local polling; receiver mode, FM frequency/preset/stereo, media title/duration and playback position/state when matching notifications are received.
- Native media player playback controls and an experimental stateful SmartShare media browser.
- UI setup and reconfiguration by IPv4 address or locally resolvable hostname, Russian/English translations and redacted diagnostics.
- No cloud, credentials, or external dependencies.

Already configured receivers can be offline during a Home Assistant restart; the integration loads and polls every 10 seconds. No absolute volume, confirmed mute state, precise HDMI input, or network power-on. A non-responding receiver is unavailable; this does not prove that it is powered off. Network power-on (including standard Wake-on-LAN) was not successful on the tested BH7530TB. HDMI-CEC can wake the receiver independently.

## Install or upgrade via Marketplace / HACS

1. Open the installation link above, or add `https://github.com/dimanoffs/ha-lg-home-theater` as a custom repository, category **Integration**.
2. Enable the Pre-release option on the repository page, then download LG Home Theater. Custom repository updates may take up to 48 hours to appear; use the repository version menu to choose a newer available version.
3. Restart Home Assistant. An already configured receiver can remain off.
4. For a first installation, add **LG Home Theater** under Settings > Devices & services, using its local IPv4 address or a hostname that resolves to one IPv4 address. Turn the receiver on for first-time setup. If already configured, do not add it again.

The minimum declared Home Assistant version is 2026.12.0. Only the BH7530TB and the HA 2026.12.3 installation have been tested so far. The project is not yet listed in the default Marketplace catalog.

## Manual installation
1. Copy the `custom_components/lg_home_theater` directory into your Home Assistant configuration's `custom_components` folder.
2. Restart Home Assistant.
3. Turn on the receiver. Go to Settings > Devices & services > Add integration > LG Home Theater. Enter the receiver IPv4 address or locally resolvable hostname and display name.
4. A DHCP reservation remains recommended for IP-based setup. Hostname-based setup requires local DNS (or mDNS if supported by HA) and one unicast IPv4 address. The name is resolved before each exchange; IPv6-only names are not supported. UDP port 9741 must be reachable in the LAN, and local port 9741 must be available to Home Assistant. Do not expose the port to the internet.

Set up and use the integration only on your own local devices. If the receiver stops responding even in LG AV Remote, check its network connection and restart the receiver.

## Entity identifiers
Entity IDs use a language-independent prefix, e.g. `media_player.lg_home_theater` and `button.lg_home_theater_navigation_up`. Additional receivers receive a distinct numbered prefix. Beta 7 migrates legacy registry entries in place and removes known duplicate legacy records belonging to the same receiver. Existing device identity is preserved. Update any external references to former entity IDs if needed. Downgrading to earlier betas is not supported after the config entry migration.

## SmartShare media browser
Open the receiver's media browser. It shows the current receiver menu. Select Home / SmartShare to open Home, then MyStorage/DLNA, browse folders/categories and play a music or video item. Browsing changes the physical receiver UI. The browser only accepts items from its live listing; if another controller changes the menu or you navigate back to a cached HA page, reopen the browser. No arbitrary URLs, queueing, standalone media server discovery or photos playback yet. Short status replies indicate unknown mode, not a confirmed HDMI input. Playback state/position are exposed only when matching event data is received; duration/title come from status XML. Polling is not a continuous connection.

## Hardware verification
The original commands have been tested on BH7530TB except subtitle and the four color keys. The new commands and color keys match the official app's network packets. On other models, check the actual response in the relevant operating mode. Input changes can interrupt ARC audio; restore ARC afterward. Open/close, audio track, sleep and mic/echo have not been implemented; their network codes are not established.

## Protocol notes
The LG AV Remote service uses UDP port 9741, a protobuf-style binary envelope and fragmented XML capabilities. The implementation uses independently observed wire messages. No LG application code or packet captures are included. Commands send a press and release; no per-command acknowledgement has been verified.

Initial key meanings came from [Controlling an LG soundbar](https://desrablog.blogspot.com/2017/11/controlling-and-lg-soundbar.html) and [LG UDAP 2.0 Service Profiles, Annex A](https://webostv.developer.lge.com/assets/netcast/NetCast-UDAP.pdf). The BH7530TB hardware test and LG AV Remote captures refined these mappings. Only subtitle still carries the Test label. A successful HA action indicates packet transmission, not actual execution.

## Development
Run `python -m unittest discover -s tests -v` for standard-library protocol and loopback transport tests. The new and color-key entities and SmartShare functions have not been independently hardware-tested in HA.

## License
MIT.
