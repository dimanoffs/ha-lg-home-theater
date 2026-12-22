"""Standard library tests of framing, XML parsing and UDP transport."""
import asyncio
import importlib
import json
import pathlib
import socket
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch

# Import the protocol module without loading Home Assistant.
pkg = types.ModuleType("lg_home_theater")
pkg.__path__ = [str(pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "lg_home_theater")]
sys.modules[pkg.__name__] = pkg
api = importlib.import_module("lg_home_theater.api")
const = importlib.import_module("lg_home_theater.const")
host = importlib.import_module("lg_home_theater.host")

XML = b"<envelope><ROAPError>200</ROAPError><device><name>WakeOnLan</name></device><serviceList><service><name>netrcu</name><feature><supportKeySet><name>3DSound</name></supportKeySet></feature></service></serviceList></envelope>"


def varint(value):
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def integer(n, value):
    return varint(n << 3) + varint(value)


def blob(n, value):
    return varint((n << 3) | 2) + varint(len(value)) + value


def reply(index, chunk, size):
    inner = (integer(1, 2) + blob(3, integer(4, 0)) +
             integer(4, index) + blob(8, chunk) +
             integer(9, len(chunk)) + integer(10, size))
    return integer(1, 2) + blob(4, integer(1, 3) + blob(4, inner))


class ProtocolTests(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(api.key_packet(25, 2).hex(), "080312002a080801120408191002")
        self.assertEqual(api.key_packet(24, 1).hex(), "080312002a080801120408181001")

    def test_remote_key_map(self):
        self.assertEqual(len(const.REMOTE_KEYS), 40)
        self.assertEqual(len({key for key, _ in const.REMOTE_KEYS.values()}), 40)
        for key, _ in const.REMOTE_KEYS.values():
            for state in (1, 2):
                packet = api.key_packet(key, state)
                self.assertEqual((packet[11], packet[13]), (key, state))
        self.assertEqual(api.key_packet(const.KEY_POWER, 2).hex(), "080312002a080801120408011002")
        self.assertEqual(api.key_packet(const.REMOTE_KEYS["mute"][0], 1).hex(), "080312002a0808011204081a1001")
        self.assertEqual(api.key_packet(const.REMOTE_KEYS["input_next"][0], 2).hex(), "080312002a0808011204084d1002")

    def test_captured_key_codes(self):
        expected = {"clear": 64, "speaker_level": 107, "sound_effect": 106,
                    "sound_3d": 87, "title_popup": 63, "disc_menu": 66,
                    "red": 31, "green": 30, "yellow": 32, "blue": 29}
        expected.update({f"digit_{i}": i + 2 for i in range(10)})
        for name, code in expected.items():
            with self.subTest(name=name):
                self.assertEqual(const.REMOTE_KEYS[name][0], code)
                self.assertEqual(api.key_packet(code, 2).hex(),
                                 f"080312002a080801120408{code:02x}1002")
                self.assertEqual(api.key_packet(code, 1).hex(),
                                 f"080312002a080801120408{code:02x}1001")

    def test_translations(self):
        root = pathlib.Path(pkg.__path__[0])
        expected = set(const.REMOTE_KEYS) | {"power_off"}
        for path in ("strings.json", "translations/en.json", "translations/ru.json"):
            with self.subTest(path=path):
                labels = json.loads((root / path).read_text(encoding="utf-8"))["entity"]["button"]
                self.assertEqual(set(labels), expected)
                self.assertEqual({key for key, label in labels.items()
                                  if label["name"].startswith(("Test:", "Тест:"))}, {"subtitle"})

    def test_invalid_key(self):
        for key, state in ((-1, 1), (128, 1), (1, 3)):
            with self.assertRaises(ValueError):
                api.key_packet(key, state)

    def test_hostname_validation(self):
        for value, expected in (("  LG-HTS.Local ", "lg-hts.local"),
                                ("lg-hts", "lg-hts"),
                                ("192.168.2.114", "192.168.2.114")):
            self.assertEqual(host.normalize_host(value), expected)
        for value in ("", "http://lg-hts", "lg-hts:9741", "a..b",
                      "999.1.1.1", "127.0.0.1", "224.0.0.1", "::1", "-abc"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                host.normalize_host(value)

    def test_xml(self):
        self.assertEqual(api.parse_capabilities(XML)["services"], ["netrcu"])
        with self.assertRaises(api.LGError):
            api.parse_capabilities(b"<!DOCTYPE x><x/>")

    def test_fragments(self):
        part = b"x" * 140
        self.assertEqual(api.capability_chunk(reply(2, part, 250)), (2, part, 250))
        self.assertIsNone(api.capability_chunk(b"\x80"))
        self.assertIsNone(api.capability_chunk(reply(1, part, 4)))


class UDPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.server.bind(("127.0.0.1", 0))
        self.server.setblocking(False)
        self.client = api.LGClient("127.0.0.1", asyncio.Lock(), port=self.server.getsockname()[1], local_port=0, timeout=0.3)

    async def asyncTearDown(self):
        self.server.close()

    async def test_capabilities(self):
        async def server():
            loop = asyncio.get_running_loop()
            msg, addr = await loop.sock_recvfrom(self.server, 4096)
            self.assertEqual(msg, api.CAPABILITIES_REQUEST)
            await loop.sock_sendto(self.server, reply(2, XML[100:], len(XML)), addr)
            await loop.sock_sendto(self.server, reply(1, XML[:100], len(XML)), addr)
        result, _ = await asyncio.gather(self.client.capabilities(), server())
        self.assertIn("WakeOnLan", result["device_features"])

    async def test_volume_key(self):
        async def server():
            loop = asyncio.get_running_loop()
            for state in (2, 1):
                packet, _ = await loop.sock_recvfrom(self.server, 4096)
                self.assertEqual(packet, api.key_packet(25, state))
        await asyncio.gather(self.client.send_key(25), server())

    async def test_power_and_remote_keys(self):
        keys = [const.KEY_POWER, const.REMOTE_KEYS["mute"][0], const.REMOTE_KEYS["input_next"][0]]
        async def server():
            loop = asyncio.get_running_loop()
            for key in keys:
                for state in (2, 1):
                    packet, _ = await loop.sock_recvfrom(self.server, 4096)
                    self.assertEqual(packet, api.key_packet(key, state))
        async def sender():
            for key in keys:
                await self.client.send_key(key)
        await asyncio.gather(sender(), server())

    async def test_hostname_resolves_again_after_ip_change(self):
        client = api.LGClient("lg-hts.local", asyncio.Lock())
        records = lambda ip: [(socket.AF_INET, socket.SOCK_DGRAM, 17, "", (ip, 9741))]
        resolver = AsyncMock(side_effect=[records("192.0.2.10"), records("192.0.2.11")])
        with patch.object(asyncio.get_running_loop(), "getaddrinfo", resolver):
            self.assertEqual(await client.resolve_host(), "192.0.2.10")
            self.assertEqual(await client.resolve_host(), "192.0.2.11")
        self.assertEqual(resolver.await_count, 2)

    async def test_hostname_resolution_failure(self):
        client = api.LGClient("lg-hts.local", asyncio.Lock())
        resolver = AsyncMock(side_effect=socket.gaierror("not found"))
        with patch.object(asyncio.get_running_loop(), "getaddrinfo", resolver):
            with self.assertRaises(api.LGError):
                await client.capabilities()

    async def test_numeric_ip_does_not_use_dns(self):
        with patch.object(asyncio.get_running_loop(), "getaddrinfo", AsyncMock()) as resolver:
            self.assertEqual(await self.client.resolve_host(), "127.0.0.1")
        resolver.assert_not_awaited()

    async def test_timeout(self):
        with self.assertRaises(api.LGError):
            await self.client.capabilities()


if __name__ == "__main__":
    unittest.main()
