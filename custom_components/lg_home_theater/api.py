"""Local LG AV Remote UDP protocol, independently implemented from packet observations."""
from __future__ import annotations

import asyncio
import ipaddress
import socket
import xml.etree.ElementTree as ET

from .const import PORT
from .host import is_unicast_address

CAPABILITIES_REQUEST = bytes.fromhex("080112001a06080322020802")
MAX_XML = 16384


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


def capability_chunk(packet: bytes) -> tuple[int, bytes, int] | None:
    """Extract indexed XML fragments from a capabilities reply."""
    try:
        outer = _fields(packet)
        if outer.get(1) != 2:
            return None
        response = _fields(_fields(outer[4])[4])
        if response.get(1) != 2 or response.get(3) != b"\x20\x00":
            return None
        index, chunk, size = response[4], response[8], response[10]
        if not (isinstance(index, int) and isinstance(chunk, bytes)
                and isinstance(size, int) and 1 <= index <= 64
                and 0 < size <= MAX_XML and 0 < len(chunk) <= size
                and response.get(9) == len(chunk)):
            return None
        return index, chunk, size
    except (ValueError, KeyError, TypeError, IndexError):
        return None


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
