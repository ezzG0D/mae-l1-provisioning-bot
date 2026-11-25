"""Input validation and sanitization helpers for safe L1 provisioning."""

from __future__ import annotations

import ipaddress
import re
from typing import Tuple

# Restrict Loopback IDs to a safe L1 range (100-999) so core lab interfaces (e.g., Loopback0) are untouched.
MIN_LOOPBACK_ID = 100
MAX_LOOPBACK_ID = 999

# Allowed Cisco IOS XE interface naming pattern for description updates.
INTERFACE_NAME_RE = re.compile(
    r"^(Loopback\d{1,4}|GigabitEthernet\d+(/\d+){0,2}|FastEthernet\d+(/\d+){0,2}|TenGigabitEthernet\d+(/\d+){0,2}|Vlan\d{1,4})$"
)

# Restrict description characters to avoid XML injection or invalid CLI characters.
SAFE_DESC_RE = re.compile(r"^[A-Za-z0-9 _\-\.\:\#\/\(\)]{1,80}$")

# Safe hostname / IP pattern for ping diagnostics.
SAFE_HOST_RE = re.compile(r"^[A-Za-z0-9\.\-\:]{1,253}$")


def validate_loopback_id(raw_id: str) -> Tuple[bool, int | str]:
    """Validate that a Loopback ID is an integer within the safe L1 range."""
    if not raw_id or not raw_id.isdigit():
        return False, f"Loopback ID must be a number between {MIN_LOOPBACK_ID} and {MAX_LOOPBACK_ID}."
    loopback_id = int(raw_id)
    if not (MIN_LOOPBACK_ID <= loopback_id <= MAX_LOOPBACK_ID):
        return (
            False,
            f"Loopback ID {loopback_id} is outside the permitted L1 range ({MIN_LOOPBACK_ID}-{MAX_LOOPBACK_ID}).",
        )
    return True, loopback_id


def validate_ipv4_address(raw_ip: str) -> Tuple[bool, str]:
    """Validate that an IP string is a valid IPv4 host address (not unspecified/multicast)."""
    try:
        addr = ipaddress.IPv4Address(raw_ip.strip())
    except ValueError:
        return False, f"Invalid IPv4 address: '{raw_ip}'."

    if addr.is_multicast or addr.is_unspecified:
        return False, f"IPv4 address '{addr}' cannot be assigned to a Loopback interface."
    return True, str(addr)


def validate_ipv4_mask(raw_mask: str) -> Tuple[bool, str]:
    """Validate a dotted-decimal IPv4 subnet mask (e.g., 255.255.255.255)."""
    try:
        net = ipaddress.IPv4Network(f"0.0.0.0/{raw_mask.strip()}", strict=False)
        return True, str(net.netmask)
    except ValueError:
        return False, f"Invalid IPv4 subnet mask: '{raw_mask}'."


def validate_interface_name(raw_name: str) -> Tuple[bool, str]:
    """Validate a Cisco IOS XE interface name (e.g., Loopback100, GigabitEthernet2)."""
    name = raw_name.strip()
    if not INTERFACE_NAME_RE.match(name):
        return (
            False,
            f"Unsupported or invalid interface name '{name}'. Example: Loopback100 or GigabitEthernet2.",
        )
    return True, name


def validate_description(raw_desc: str) -> Tuple[bool, str]:
    """Sanitize and validate an interface description for safe XML/NETCONF payloads."""
    desc = raw_desc.strip()
    if not desc:
        return False, "Description cannot be empty."
    if not SAFE_DESC_RE.match(desc):
        return (
            False,
            "Description must be 1-80 characters and contain only letters, numbers, spaces, and _ - . : # / ( ).",
        )
    return True, desc


def validate_host(raw_host: str) -> Tuple[bool, str]:
    """Validate a hostname or IP for safe ICMP ping diagnostics."""
    host = raw_host.strip()
    if not SAFE_HOST_RE.match(host) or host.startswith("-"):
        return False, f"Invalid hostname or IP address: '{raw_host}'."
    return True, host


def validate_cidr(raw_cidr: str) -> Tuple[bool, ipaddress.IPv4Network | ipaddress.IPv6Network | str]:
    """Validate an IPv4 or IPv6 CIDR block."""
    try:
        network = ipaddress.ip_network(raw_cidr.strip(), strict=False)
        return True, network
    except ValueError:
        return False, f"Invalid CIDR block: '{raw_cidr}'. Example: 192.168.10.0/24."
