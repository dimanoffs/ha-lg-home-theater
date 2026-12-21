# LG Home Theater for Home Assistant

Experimental local integration for legacy LG AV Remote-compatible receivers. Not an official LG product.

**Status:** beta; the BH7530TB has been tested with a direct UDP volume-down command in HDMI-ARC. Volume-up packets, capability queries and replies were observed. End-to-end Home Assistant testing is pending. Other models are not verified.

## Features
- Relative volume up/down, with no fabricated absolute volume.
- Reachability and device capabilities via local polling.
- UI setup and redacted diagnostics.
- No cloud, credentials, or external dependencies.

No power, mute, absolute volume, source switching, Wake-on-LAN, or playback controls are exposed in this release. A non-responding receiver is unavailable; this does not prove that it is powered off.

## Manual installation
1. Copy the `custom_components/lg_home_theater` directory into your Home Assistant configuration's `custom_components` folder.
2. Restart Home Assistant.
3. Turn on the receiver. Go to Settings > Devices & services > Add integration > LG Home Theater. Enter the receiver IPv4 address and name.
4. Reserve the IP in DHCP. UDP port 9741 must be reachable in the LAN, and local port 9741 must be available to Home Assistant. Do not expose the port to the internet.

Set up and use the integration only on your own local devices. If the receiver stops responding even in LG AV Remote, check its network connection and restart the receiver.

## Dashboard
Use the standard Tile card with **media-player-playback** controls:
```yaml
features:
  - type: media-player-playback
    controls:
      - volume_down
      - volume_up
```

## Protocol notes
The LG AV Remote service uses UDP port 9741, a protobuf-style binary envelope and fragmented XML capabilities. The implementation uses independently observed wire messages. No LG application code or packet captures are included. Commands send a press and release; no per-command acknowledgement has been verified.

## Development
Run `python -m unittest discover -s tests -v` for standard-library protocol and loopback transport tests. The HA integration itself still needs an end-to-end test in Home Assistant 2026.12.

## License
MIT.
