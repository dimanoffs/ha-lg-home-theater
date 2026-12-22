# LG Home Theater for Home Assistant

<img src="custom_components/lg_home_theater/brand/icon.png" alt="LG Home Theater integration icon" width="96" height="96">

[![Install via Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=dimanoffs&repository=ha-lg-home-theater&category=integration)

[Русская документация](README.ru.md) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/dimanoffs/ha-lg-home-theater/issues/new/choose)

Experimental local integration for legacy LG AV Remote-compatible receivers. Not an official LG product.

**Status:** 0.1.0-beta.4 (offline startup fix and hostname support; controls unchanged). Relative volume up/down confirmed with beta.1 on LG BH7530TB in Home Assistant 2026.12.3, and power off confirmed by directly sending the UDP key. New beta entities still need hardware testing. Other models are not verified.

## Features
- Relative volume up/down and power off via media player, plus a separate power-off button.
- 24 independently testable candidate buttons for mute, inputs, navigation, playback, subtitles, repeat, and color keys.
- Reachability and device capabilities via local polling.
- UI setup and reconfiguration by IPv4 address or locally resolvable hostname, Russian/English translations and redacted diagnostics.
- No cloud, credentials, or external dependencies.

Already configured receivers can be offline during a Home Assistant restart; the integration loads and polls every 30 seconds. No absolute volume, confirmed mute/input/playback state, or network power-on. A non-responding receiver is unavailable; this does not prove that it is powered off. Network power-on (including standard Wake-on-LAN) was not successful on the tested BH7530TB. HDMI-CEC can wake the receiver independently.

## Install or upgrade via Marketplace / HACS

1. Open the installation link above, or add `https://github.com/dimanoffs/ha-lg-home-theater` as a custom repository, category **Integration**.
2. Enable the Pre-release option on the repository page, then download LG Home Theater. Custom repository updates may take up to 48 hours to appear; use the repository version menu to choose a newer available version.
3. Restart Home Assistant. An already configured receiver can remain off.
4. For a first installation, add **LG Home Theater** under Settings > Devices & services, using its local IPv4 address or a hostname that resolves to one IPv4 address. Turn the receiver on for first-time setup. If already configured, do not add it again.

The minimum declared Home Assistant version is 2026.12.0. Only the BH7530TB and the HA 2026.12.3 installation have been tested so far. The project is not yet listed in the default Marketplace catalog.

## Manual upgrade from beta.1
Replace the existing `custom_components/lg_home_theater` folder with the new one and restart Home Assistant. An already configured receiver may remain off at startup; entities remain unavailable until the receiver answers. The existing config entry and media player unique ID are preserved. If the address has changed or you want to use a hostname, open the integration's menu and select Reconfigure, then enter the current IP or local DNS name. Only use this for the same physical receiver.

## Manual installation
1. Copy the `custom_components/lg_home_theater` directory into your Home Assistant configuration's `custom_components` folder.
2. Restart Home Assistant.
3. Turn on the receiver. Go to Settings > Devices & services > Add integration > LG Home Theater. Enter the receiver IPv4 address or locally resolvable hostname and display name.
4. A DHCP reservation remains recommended for IP-based setup. Hostname-based setup requires local DNS (or mDNS if supported by HA) and one unicast IPv4 address. The name is resolved before each exchange; IPv6-only names are not supported. UDP port 9741 must be reachable in the LAN, and local port 9741 must be available to Home Assistant. Do not expose the port to the internet.

Set up and use the integration only on your own local devices. If the receiver stops responding even in LG AV Remote, check its network connection and restart the receiver.

## One-pass hardware test
Open the LG Home Theater device page in HA. Test each command separately and note the actual response on the receiver/TV. Test navigation in the receiver menu and playback commands while playing media. Input changes can interrupt ARC audio; restore ARC afterward. Test power off last. Do not use the test buttons in automations until their function is confirmed.
- Volume +/-
- Mute toggle; press again to restore sound
- Cycle input and alternative input menu
- Home, menu, back, directions, OK
- Play, pause, stop, next, previous, fast-forward, rewind, repeat, subtitle
- Four color keys, if applicable
- Power off (last)

## Protocol notes
The LG AV Remote service uses UDP port 9741, a protobuf-style binary envelope and fragmented XML capabilities. The implementation uses independently observed wire messages. No LG application code or packet captures are included. Commands send a press and release; no per-command acknowledgement has been verified.

Candidate keys for mute and input cycling use the identical packet framing reported in [Controlling an LG soundbar](https://desrablog.blogspot.com/2017/11/controlling-and-lg-soundbar.html). Other candidate key meanings use [LG UDAP 2.0 Service Profiles, Annex A](https://webostv.developer.lge.com/assets/netcast/NetCast-UDAP.pdf), a TV protocol document, not a guarantee of Blu-ray receiver compatibility. All 24 candidate buttons are explicitly labelled Test. A successful HA action indicates packet transmission, not actual execution.

## Development
Run `python -m unittest discover -s tests -v` for standard-library protocol and loopback transport tests. The new HA entities still need an end-to-end hardware test in Home Assistant.

## License
MIT.
