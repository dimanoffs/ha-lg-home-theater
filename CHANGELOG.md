# Changelog

[На русском](CHANGELOG.ru.md)

Changes are listed newest first. Experimental controls are not advertised as verified hardware functions. All listed versions are pre-releases.

## [0.1.0-beta.7](https://github.com/dimanoffs/ha-lg-home-theater/releases/tag/v0.1.0-beta.7) · 2026-12-23

### Changed
- Language-independent English entity IDs for the media player and all 45 buttons, with semantic command keys and distinct prefixes for multiple receivers.
- Automatic registry migration preserves existing device identity and entity settings, renames legacy entries and removes known duplicates within the same config entry.
- Command codes, button ordering and functionality unchanged.

### Verification
- Automated registry migration and protocol regression tests. Live Home Assistant migration still requires verification.
- Existing references to renamed entities may need updating. Downgrade to older betas after config entry migration is unsupported.

## [0.1.0-beta.6](https://github.com/dimanoffs/ha-lg-home-theater/releases/tag/v0.1.0-beta.6) · 2026-12-22

### Added
- Poll syncStatus: receiver mode, radio parameters, metadata and matching playback events. Poll every 10 seconds; capability fallback for receivers without status support.
- Native playback controls and experimental stateful SmartShare media browser with validated indexed navigation and file selection.
- Captured FUNCTION (108), INFO/MENU (45), next/previous track (53/54). Previously working codes remain available as alternatives.
- Grouped and numbered button labels for logical ordering in the device page.
- Parsing and transport tests, including malformed ampersands and stale media listings.

### Limitations
- New functionality is inferred from official app captures and software-tested; HA hardware testing remains outstanding. The browser controls the physical receiver menu, not arbitrary URLs or a full independent media library.
- No absolute volume, true mute state, precise HDMI input, power-on, or guaranteed playback event delivery. Existing entity IDs retained; user-customized names may not follow default ordering.

## [0.1.0-beta.5](https://github.com/dimanoffs/ha-lg-home-theater/releases/tag/v0.1.0-beta.5) · 2026-12-22

### Added
- 16 remote buttons from LG AV Remote packet captures: digits 0–9, Clear, Speaker level, Sound effect, 3D sound, Title / Pop-up and Disc menu.
- Regression tests for captured key codes and translations.

### Changed
- Correct labels: code 47 cycles sources (FUNCTION); code 77 switches Optical / TV Sound. Existing unique IDs and codes are unchanged.
- Removed Test prefix from hardware-tested commands and captured color keys. Subtitle retains the Test label.

### Verification
- Previous commands confirmed on BH7530TB, except subtitle and color keys. New and color-key codes confirmed in LG AV Remote captures, not independently tested through HA.
- Open/close, audio track, sleep and mic/echo remain unimplemented; no network power-on or actual volume/input state.

## [0.1.0-beta.4](https://github.com/dimanoffs/ha-lg-home-theater/releases/tag/v0.1.0-beta.4) · 2026-12-22

### Fixed
- Existing config entries now load even when the receiver is offline at startup. Entities are unavailable until the receiver replies; periodic polling resumes without a Home Assistant restart.
- First-time setup still validates a live receiver.

### Added
- IPv4 or locally resolvable DNS hostname in setup and reconfiguration. DNS is resolved asynchronously per exchange; numerical IPv4 addresses bypass DNS.
- Alias duplicate checks for currently resolvable entries, updated translations, and regression tests (14 tests total, including a simulated HA offline startup and recovery).

### Limitations
- Hostnames must resolve to one unicast IPv4 address; no automatic discovery or IPv6 support.
- Network unavailability does not confirm that power is off. Existing entity IDs and command mappings are unchanged.

## [0.1.0-beta.3](https://github.com/dimanoffs/ha-lg-home-theater/releases/tag/v0.1.0-beta.3) · 2026-12-22

### Added
- Original square integration icon in 256 × 256 and 512 × 512 PNG sizes, shipped locally in `brand/` for Home Assistant 2026.3+.
- Project icon in both README files.

### Changed
- Branding only; remote commands, device identifiers, configuration and protocol are unchanged from beta.2.

## [0.1.0-beta.2](https://github.com/dimanoffs/ha-lg-home-theater/releases/tag/v0.1.0-beta.2) · 2026-12-22

### Added
- Power-off via `media_player.turn_off` and a dedicated power-off button.
- 24 experimental remote-control buttons:
  - audio: mute toggle;
  - inputs: cycle input and alternative input menu;
  - navigation: Home, Menu, Back, Up, Down, Left, Right, OK;
  - playback: Play, Pause, Stop, Next, Previous, Fast forward, Rewind, Repeat, Subtitle;
  - four color keys.
- Configuration flow for changing the IP address of the same receiver without replacing its existing media player or device record.
- English and Russian names for the new entities.

### Changed
- Diagnostics now report power-off support, lack of power-on support and experimental key codes.
- Protocol and UDP loopback tests extended from 6 to 9.
- Added Marketplace/HACS installation documentation, GitHub issue template and protocol-test workflow.

### Verification
- Relative volume up/down: verified on LG BH7530TB with beta.1 in HA 2026.12.3.
- Power-off packet: verified directly on the receiver; the new HA entity itself still requires testing.
- All 9 local automated tests passed. The 24 experimental commands are not hardware-verified on BH7530TB.

### Known limitations
- No network power-on (standard Wake-on-LAN was unsuccessful on the tested unit).
- No absolute volume or confirmed mute, input and playback state.
- A successful HA action indicates transmission, not confirmation of execution.
- Other receiver models are untested.

## [0.1.0-beta.1](https://github.com/dimanoffs/ha-lg-home-theater/releases/tag/v0.1.0-beta.1) · 2026-12-21

### Added
- Initial local LG AV Remote-compatible UDP transport (port 9741) with press/release framing and capability-response parsing.
- One receiver media player with relative volume up and down.
- Reachability and capability polling every 30 seconds; unavailable on a failed response.
- UI setup by local IPv4 address, duplicate-address check and English/Russian translations.
- Redacted diagnostics, manifest and initial HACS repository structure.
- Six protocol and UDP loopback tests.

### Verification
- Relative volume up/down confirmed on LG BH7530TB in HA 2026.12.3 after the beta was prepared.

### Known limitations
- No power control, mute, input switching, playback control or absolute volume.
- No network power-on or IP reconfiguration from the UI.
- Other models untested.
