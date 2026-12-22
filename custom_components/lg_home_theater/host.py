"""Validate IPv4 addresses and local DNS hostnames."""
import ipaddress
import re

_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")


def is_unicast_address(address: ipaddress.IPv4Address) -> bool:
    """Reject addresses that cannot identify a receiver on the network."""
    return not (address.is_multicast or address.is_unspecified
                or address.is_loopback or address.is_reserved)


def normalize_host(value: str) -> str:
    """Accept IPv4 or a DNS hostname, not a URL, port, or IPv6 address."""
    host = value.strip().lower().removesuffix(".")
    try:
        address = ipaddress.IPv4Address(host)
    except ValueError:
        if (len(host) > 253 or not host or all(c in "0123456789." for c in host)
                or not all(_LABEL.fullmatch(label) for label in host.split("."))):
            raise ValueError("Invalid IPv4 address or hostname") from None
        return host
    if not is_unicast_address(address):
        raise ValueError("Invalid receiver IPv4 address")
    return str(address)
