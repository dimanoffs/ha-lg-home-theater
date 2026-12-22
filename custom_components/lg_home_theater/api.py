"""Local LG AV Remote UDP protocol, independently implemented from packet observations."""
from __future__ import annotations

import asyncio
import ipaddress
import socket
import hashlib
import json
import re
import xml.etree.ElementTree as ET

from .const import PORT
from .host import is_unicast_address

CAPABILITIES_REQUEST = bytes.fromhex("080112001a06080322020802")
STATUS_REQUEST = bytes.fromhex("080112001a06080322020805")
MAX_XML = 16384
MAX_STATUS_XML = 262144


class LGError(Exception):
    """Network or protocol failure."""


def key_packet(key: int, state: int) -> bytes:
    """Encode a remote key press (2) or release (1)."""
    if not 0 <= key <= 127 or state not in (1, 2):
        raise ValueError("Invalid key or state")
    return bytes((8, 3, 18, 0, 42, 8, 8, 1, 18, 4, 8, key, 16, state))


def _varint(data: bytes, pos: int) -> tuple[int, int]:
    value = 0
    for shift in range(0, 70, 7):
        if pos >= len(data):
            raise ValueError("Truncated varint")
        item = data[pos]
        pos += 1
        value |= (item & 127) << shift
        if not item & 128:
            return value, pos
    raise ValueError("Oversized varint")


def _fields(data: bytes) -> dict:
    """Decode only wire types seen in this protocol; reject malformed messages."""
    fields = {}
    pos = 0
    while pos < len(data):
        tag, pos = _varint(data, pos)
        number, wire = tag >> 3, tag & 7
        if not number or number in fields:
            raise ValueError("Unexpected field")
        if wire == 0:
            value, pos = _varint(data, pos)
        elif wire == 2:
            size, pos = _varint(data, pos)
            if size > len(data) - pos:
                raise ValueError("Truncated field")
            value = data[pos:pos + size]
            pos += size
        else:
            raise ValueError("Unsupported wire type")
        fields[number] = value
    return fields


def _xml_chunk(packet: bytes, kind: int, marker: bytes, limit: int) -> tuple[int, bytes, int] | None:
    """Extract indexed XML fragments from a capabilities reply."""
    try:
        outer = _fields(packet)
        if outer.get(1) != 2:
            return None
        response = _fields(_fields(outer[4])[4])
        if response.get(1) != kind or response.get(3) != marker:
            return None
        index, chunk, size = response[4], response[8], response[10]
        if not (isinstance(index, int) and isinstance(chunk, bytes)
                and isinstance(size, int) and 1 <= index <= (limit + 511) // 512 + 32
                and 0 < size <= limit and 0 < len(chunk) <= size
                and response.get(9) == len(chunk)):
            return None
        return index, chunk, size
    except (ValueError, KeyError, TypeError, IndexError):
        return None


def capability_chunk(packet: bytes):
    return _xml_chunk(packet, 2, b"\x20\x00", MAX_XML)


def status_chunk(packet: bytes):
    return _xml_chunk(packet, 5, b"\x38\x00", MAX_STATUS_XML)


def _short_status(packet: bytes) -> bool:
    try:
        outer = _fields(packet)
        response = _fields(_fields(outer[4])[4])
        return (outer.get(1) == 2 and response.get(1) == 5
                and response.get(3) == b"\x38\x01" and 8 not in response)
    except (ValueError, KeyError, TypeError):
        return False


def _text(element, tag):
    return (element.findtext(tag) or "").strip()


def _number(value):
    try:
        result = int(value)
        return result if 0 <= result <= 2147483647 else None
    except (ValueError, TypeError):
        return None


def parse_status(xml: bytes) -> dict:
    """Parse observed syncStatus; repair unescaped ampersands only."""
    if len(xml) > MAX_STATUS_XML or b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
        raise LGError("Invalid status XML")
    xml = re.sub(rb"&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[0-9a-fA-F]+;)", b"&amp;", xml)
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise LGError("Invalid status XML") from exc
    if root.tag != "syncStatus":
        raise LGError("Unexpected status XML")
    basic = root.find("basicInformation")
    if basic is None:
        raise LGError("Missing basic information")
    status = {name: _text(basic, name) for name in (
        "linkedMediaType", "linkedMediaName", "mediaType", "path", "now",
        "title", "artist", "album", "freq", "band", "preset", "stereo", "station")}
    status["mode"] = _text(root, "type") or None
    for name in ("initTime", "totalTime", "numOfContents", "offsetIndex", "endIndex"):
        status[name] = _number(_text(basic, name))
    items = []
    seen = set()
    for item in root.findall("./itemList/item"):
        index = _number(_text(item, "itemIndex"))
        if index is None or index in seen:
            raise LGError("Invalid media listing index")
        seen.add(index)
        items.append({"index": index, "name": _text(item, "name"),
                      "type": _text(item, "itemType")})
    status["items"] = items
    return status


def playback_event(packet: bytes) -> dict | None:
    """Parse observed playback notification, not a command acknowledgement."""
    try:
        outer = _fields(packet)
        event = _fields(outer[6])
        if outer.get(1) != 4 or event.get(1) != 2:
            return None
        state = _fields(event[2]).get(2)
        position = event.get(4)
        name = event.get(6)
        if state not in (2, 4) or not isinstance(position, int) or not isinstance(name, bytes):
            return None
        return {"playback_state": "playing" if state == 2 else "paused",
                "position": position, "now": name.decode("utf-8")}
    except (ValueError, KeyError, TypeError, UnicodeError):
        return None


def _encode_varint(value):
    if not isinstance(value, int) or value < 0:
        raise ValueError("Invalid integer")
    result = bytearray()
    while value >= 128:
        result.append((value & 127) | 128)
        value >>= 7
    return bytes(result + bytes([value]))


def _integer(field, value):
    return _encode_varint(field << 3) + _encode_varint(value)


def _blob(field, value):
    return _encode_varint((field << 3) | 2) + _encode_varint(len(value)) + value


def menu_packet(action: int, index: int, mode: str) -> bytes:
    """Encode the observed indexed SmartShare/menu commands."""
    if action not in (7, 9, 10, 11) or mode not in ("home", "smartShare", "inputDevice"):
        raise ValueError("Unsupported media command")
    if not 0 <= index <= 2147483647:
        raise ValueError("Invalid item index")
    body = _integer(1, action) + _integer(3, index) + _blob(4, mode.encode())
    return b"\x08\x03\x12\x00" + _blob(5, _integer(1, 3) + _blob(4, body))


def listing_token(status):
    """Opaque fingerprint of current menu, independent of playback position."""
    values = [status.get(k) for k in ("mode", "path", "linkedMediaName", "mediaType", "items")]
    return hashlib.sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()[:24]


def listing_actions(status):
    """Only expose observed navigation and file selection operations."""
    mode = status.get("mode")
    result = []
    for item in status.get("items", []):
        kind = item["type"]
        action = None
        if mode in ("home", "inputDevice") and kind == "DLNA":
            action = 11
        elif mode == "smartShare":
            if kind == "FOLDER":
                action = 9
            elif kind == "UPFOLDER":
                action = 23  # BACK, captured while moving to parent
            elif kind in ("MUSIC", "MOVIE"):
                action = 7
        if action is not None:
            result.append({**item, "action": action})
    if mode == "smartShare":
        result.extend({"name": name, "index": idx, "type": "CATEGORY", "action": 10}
                      for idx, name in enumerate(("Movie", "Photo", "Music"))
                      if status.get("mediaType") != name.upper())
        result.append({"name": "Media devices", "index": 0, "type": "CATEGORY", "action": 11})
    return result


def parse_capabilities(xml: bytes) -> dict:
    """Return only non-identifying service and capability names."""
    if len(xml) > MAX_XML or b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
        raise LGError("Invalid capability XML")
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise LGError("Invalid capability XML") from exc
    if root.tag != "envelope" or root.findtext("ROAPError") != "200":
        raise LGError("Device did not acknowledge capability request")
    services = []
    features = {}
    for service in root.findall("./serviceList/service"):
        name = service.findtext("name")
        if name:
            services.append(name)
        for feature in service.findall("./feature/*"):
            features[feature.tag] = [n.text for n in feature.findall("name") if n.text]
    if "netrcu" not in services:
        raise LGError("Device did not advertise remote control")
    return {
        "services": services,
        "device_features": [n.text for n in root.findall("./device/name") if n.text],
        "remote_features": features,
    }


class LGClient:
    """Serialize exchanges on LG's fixed local UDP port."""

    def __init__(self, host: str, lock: asyncio.Lock, *,
                 port: int = PORT, local_port: int = PORT, timeout: float = 3.0):
        self.host = host
        self.lock = lock
        self.port = port
        self.local_port = local_port
        self.timeout = timeout

    async def resolve_host(self) -> str:
        """Resolve a local DNS name asynchronously; numeric IP needs no DNS."""
        try:
            return str(ipaddress.IPv4Address(self.host))
        except ValueError:
            pass
        try:
            async with asyncio.timeout(self.timeout):
                records = await asyncio.get_running_loop().getaddrinfo(
                    self.host, self.port, family=socket.AF_INET,
                    type=socket.SOCK_DGRAM,
                )
        except (OSError, TimeoutError) as exc:
            raise LGError("Cannot resolve receiver hostname") from exc
        addresses = {ipaddress.IPv4Address(record[4][0]) for record in records}
        if len(addresses) != 1 or not all(map(is_unicast_address, addresses)):
            raise LGError("Receiver hostname must resolve to one unicast IPv4 address")
        return str(addresses.pop())

    def _socket(self, address: str) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(("0.0.0.0", self.local_port))
            sock.connect((address, self.port))
            sock.setblocking(False)
            return sock
        except BaseException:
            sock.close()
            raise

    async def capabilities(self) -> dict:
        """Request capabilities; reassemble all response fragments."""
        address = await self.resolve_host()
        async with self.lock:
            try:
                loop = asyncio.get_running_loop()
                with self._socket(address) as sock:
                    await loop.sock_sendall(sock, CAPABILITIES_REQUEST)
                    fragments: dict[int, bytes] = {}
                    total = None
                    async with asyncio.timeout(self.timeout):
                        while True:
                            packet = await loop.sock_recv(sock, 65535)
                            part = capability_chunk(packet)
                            if part is None:
                                continue
                            index, chunk, size = part
                            if total is not None and total != size:
                                raise LGError("Inconsistent response length")
                            if index in fragments and fragments[index] != chunk:
                                raise LGError("Conflicting response fragments")
                            total = size
                            fragments[index] = chunk
                            received = sum(map(len, fragments.values()))
                            if received > total:
                                raise LGError("Oversized response")
                            if received == total and set(fragments) == set(range(1, len(fragments) + 1)):
                                return parse_capabilities(b"".join(fragments[i] for i in sorted(fragments)))
            except (OSError, TimeoutError) as exc:
                raise LGError("No valid response from LG remote service") from exc

    async def send_key(self, key: int) -> None:
        """Send press and release; no execution acknowledgement is available."""
        press, release = key_packet(key, 2), key_packet(key, 1)
        address = await self.resolve_host()
        async with self.lock:
            try:
                loop = asyncio.get_running_loop()
                with self._socket(address) as sock:
                    async with asyncio.timeout(self.timeout):
                        await loop.sock_sendall(sock, press)
                        try:
                            await asyncio.sleep(0.1)
                        finally:
                            await loop.sock_sendall(sock, release)
            except (OSError, TimeoutError) as exc:
                raise LGError("Unable to send remote command") from exc

    async def _read_status(self, sock):
        """Read a fresh status on a locked socket; short replies mean unknown mode."""
        loop = asyncio.get_running_loop()
        await loop.sock_sendall(sock, STATUS_REQUEST)
        fragments = {}
        total = None
        event = None
        async with asyncio.timeout(self.timeout):
            while True:
                packet = await loop.sock_recv(sock, 65535)
                if _short_status(packet):
                    return {"mode": None, "items": []}
                candidate = playback_event(packet)
                if candidate:
                    event = candidate
                part = status_chunk(packet)
                if part is None:
                    continue
                index, chunk, size = part
                if total is not None and total != size:
                    raise LGError("Inconsistent status length")
                if index in fragments and fragments[index] != chunk:
                    raise LGError("Conflicting status fragments")
                total = size
                fragments[index] = chunk
                received = sum(map(len, fragments.values()))
                if received > total:
                    raise LGError("Oversized status")
                if received == total and set(fragments) == set(range(1, len(fragments) + 1)):
                    status = parse_status(b"".join(fragments[i] for i in sorted(fragments)))
                    break
        if status["mode"] == "playback" and status.get("now"):
            # Events may be delivered during the request or in the next second.
            if not event or event["now"] != status["now"]:
                event = None
                try:
                    async with asyncio.timeout(min(1.3, self.timeout)):
                        while True:
                            candidate = playback_event(await loop.sock_recv(sock, 65535))
                            if candidate and candidate["now"] == status["now"]:
                                event = candidate
                                break
                except TimeoutError:
                    pass
            if event:
                status.update(event)
        return status

    async def status(self):
        address = await self.resolve_host()
        async with self.lock:
            try:
                with self._socket(address) as sock:
                    return await self._read_status(sock)
            except (OSError, TimeoutError) as exc:
                raise LGError("No current status from LG receiver") from exc

    async def navigate(self, token: str, action: int, index: int):
        """Revalidate current listing before selecting an indexed item."""
        address = await self.resolve_host()
        async with self.lock:
            try:
                loop = asyncio.get_running_loop()
                with self._socket(address) as sock:
                    current = await self._read_status(sock)
                    if listing_token(current) != token or not any(
                        a["action"] == action and a["index"] == index for a in listing_actions(current)
                    ):
                        raise LGError("Media listing changed; reopen the media browser")
                    if action == 23:
                        await loop.sock_sendall(sock, key_packet(23, 2))
                        try:
                            await asyncio.sleep(0.1)
                        finally:
                            await loop.sock_sendall(sock, key_packet(23, 1))
                    else:
                        await loop.sock_sendall(sock, menu_packet(action, index, current["mode"]))
                    # Confirm a new menu rather than trusting an index after the action.
                    for _ in range(3):
                        await asyncio.sleep(0.6)
                        updated = await self._read_status(sock)
                        if updated.get("mode") and listing_token(updated) != token:
                            return updated
                    raise LGError("No confirmed menu change; reopen the media browser")
            except (OSError, TimeoutError) as exc:
                raise LGError("LG media navigation timed out") from exc
