"""L1 network diagnostic helpers (ping and offline subnet analysis)."""

from __future__ import annotations

import ipaddress
import platform
import re
import subprocess
from typing import Any, Dict

from src.validators import validate_cidr, validate_host


def ping_host(host: str, count: int = 2, timeout_sec: int = 2) -> Dict[str, Any]:
    """Run a cross-platform ICMP ping check and parse reachability + average latency."""
    valid, cleaned = validate_host(host)
    if not valid:
        return {"ok": False, "host": host, "reachable": False, "error": cleaned}

    is_windows = platform.system().lower().startswith("win")
    if is_windows:
        cmd = ["ping", "-n", str(count), "-w", str(timeout_sec * 1000), cleaned]
    else:
        cmd = ["ping", "-c", str(count), "-W", str(timeout_sec), cleaned]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=(count * timeout_sec) + 5,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": True,
            "host": cleaned,
            "reachable": False,
            "avg_ms": None,
            "summary": "Ping timed out.",
        }
    except OSError as exc:
        return {"ok": False, "host": cleaned, "reachable": False, "error": str(exc)}

    output = f"{proc.stdout}\n{proc.stderr}"
    reachable = proc.returncode == 0
    avg_ms = _extract_avg_latency_ms(output)
    return {
        "ok": True,
        "host": cleaned,
        "reachable": reachable,
        "avg_ms": avg_ms,
        "summary": "Host is reachable" if reachable else "Host is unreachable",
    }


def _extract_avg_latency_ms(ping_output: str) -> str | None:
    """Extract average latency in ms from Windows or Linux/macOS ping output."""
    win_match = re.search(r"Average\s*=\s*(\d+(?:\.\d+)?)\s*ms", ping_output, re.IGNORECASE)
    if win_match:
        return f"{win_match.group(1)} ms"

    unix_match = re.search(
        r"min/avg/max/(?:mdev|stddev)\s*=\s*[\d\.]+/([\d\.]+)/", ping_output, re.IGNORECASE
    )
    if unix_match:
        return f"{unix_match.group(1)} ms"
    return None


def analyze_subnet(raw_cidr: str) -> Dict[str, Any]:
    """Analyze an IPv4 or IPv6 CIDR block offline for L1 support technicians."""
    valid, result = validate_cidr(raw_cidr)
    if not valid:
        return {"ok": False, "error": str(result)}

    net = result
    assert isinstance(net, (ipaddress.IPv4Network, ipaddress.IPv6Network))

    if isinstance(net, ipaddress.IPv4Network):
        hosts = list(net.hosts()) if net.num_addresses <= 65536 else None
        if net.prefixlen >= 31:
            usable_hosts = net.num_addresses
            host_range = f"{net.network_address} - {net.broadcast_address}"
        else:
            usable_hosts = max(net.num_addresses - 2, 0)
            first_host = net.network_address + 1
            last_host = net.broadcast_address - 1
            host_range = f"{first_host} - {last_host}" if hosts is None or hosts else "N/A"
        return {
            "ok": True,
            "version": "IPv4",
            "cidr": str(net),
            "network": str(net.network_address),
            "netmask": str(net.netmask),
            "wildcard": str(net.hostmask),
            "broadcast": str(net.broadcast_address),
            "usable_hosts": usable_hosts,
            "host_range": host_range,
        }

    return {
        "ok": True,
        "version": "IPv6",
        "cidr": str(net),
        "network": str(net.network_address),
        "netmask": str(net.netmask),
        "wildcard": str(net.hostmask),
        "broadcast": "N/A (IPv6)",
        "usable_hosts": net.num_addresses,
        "host_range": f"{net.network_address} - {net.broadcast_address}",
    }
