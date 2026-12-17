"""Command parser and router for Mae Team L1 Support Provisioning Chatbot."""

from __future__ import annotations

import html
import shlex
from typing import Callable, Dict, List, Optional

from src.diagnostics import analyze_subnet, ping_host
from src.netconf_service import NetconfService

HELP_TEXT = """### Mae Team — L1 Support Provisioning Bot
Available commands:
- `/help` — Show this command reference.
- `/status` — Query router interfaces via **NETCONF**.
- `/provision loopback <id> <ip> [description]` — Provision a Loopback interface (`id`: 100–999) via **NETCONF**.
- `/desc <interface> <description>` — Update an interface description (e.g., `/desc Loopback100 Ticket-1042`).
- `/delete loopback <id>` — Remove a provisioned Loopback interface (`id`: 100–999).
- `/ping <host>` — Check ICMP reachability and average latency.
- `/subnet <cidr>` — Analyze an IPv4/IPv6 CIDR subnet offline.

*Example:* `/provision loopback 105 10.105.0.1 "L1-Ticket-204"`"""


class CommandRouter:
    """Parses incoming Webex text commands and dispatches them to NETCONF/diagnostic services."""

    def __init__(
        self,
        netconf_service: NetconfService,
        ping_fn: Callable[[str], Dict] = ping_host,
        subnet_fn: Callable[[str], Dict] = analyze_subnet,
    ) -> None:
        self.netconf = netconf_service
        self.ping_fn = ping_fn
        self.subnet_fn = subnet_fn

    def handle_message(self, raw_text: str, sender: str = "L1 Technician") -> Optional[str]:
        """Parse a raw Webex message and return a Markdown reply, or None if not a command."""
        text = (raw_text or "").strip()
        if not text:
            return None

        # Strip leading bot mention if user typed "@BotName /status"
        if not text.startswith("/"):
            slash_idx = text.find("/")
            if slash_idx == -1:
                return None
            text = text[slash_idx:].strip()

        # Decode Webex HTML entities (e.g. &quot;) and normalize smart quotes
        text = html.unescape(text)
        text = (
            text.replace("\u201c", '"')
            .replace("\u201d", '"')
            .replace("\u2018", "'")
            .replace("\u2019", "'")
        )

        try:
            tokens = shlex.split(text)
        except ValueError:
            return "**Syntax Error:** Unclosed quotation mark in command. Type `/help` for usage."

        if not tokens:
            return None

        cmd = tokens[0].lower()
        args = tokens[1:]

        if cmd in ("/help", "/commands"):
            return HELP_TEXT
        if cmd == "/status":
            return self._handle_status()
        if cmd == "/provision":
            return self._handle_provision(args, sender)
        if cmd == "/desc":
            return self._handle_desc(args, sender)
        if cmd == "/delete":
            return self._handle_delete(args, sender)
        if cmd == "/ping":
            return self._handle_ping(args)
        if cmd == "/subnet":
            return self._handle_subnet(args)

        return f"Unknown command `{cmd}`. Type `/help` to view available L1 provisioning commands."

    def _handle_status(self) -> str:
        res = self.netconf.get_interfaces()
        if not res.get("ok"):
            return f"**NETCONF Error (`{res.get('host')}`):** {res.get('error')}"

        interfaces: List[Dict[str, str]] = res.get("interfaces", [])
        if not interfaces:
            return f"**Device `{res['host']}`:** No interfaces returned via NETCONF."

        lines = [f"### Interface Status (`{res['host']}` via NETCONF)"]
        for item in interfaces:
            state = "UP" if str(item.get("enabled")).lower() == "true" else "DOWN"
            lines.append(
                f"- **{item['name']}** | `{state}` | IP: `{item['ipv4']}` | Desc: *{item['description']}*"
            )
        return "\n".join(lines)

    def _handle_provision(self, args: List[str], sender: str) -> str:
        if len(args) < 3 or args[0].lower() != "loopback":
            return (
                "**Usage:** `/provision loopback <id> <ip> [description]`\n"
                "*Example:* `/provision loopback 105 10.105.0.1 \"L1-Ticket-204\"`"
            )

        lb_id = args[1]
        ip_addr = args[2]
        desc = " ".join(args[3:]) if len(args) > 3 else f"Provisioned by {sender}"

        res = self.netconf.provision_loopback(
            raw_loopback_id=lb_id,
            raw_ip=ip_addr,
            raw_description=desc,
        )
        if not res.get("ok"):
            return f"**Provisioning Failed:** {res.get('error')}"

        return (
            f"### Provisioning Successful (`{res['host']}`)\n"
            f"- **Interface:** `{res['interface']}`\n"
            f"- **IPv4 Address:** `{res['ip']} / {res['netmask']}`\n"
            f"- **Description:** {res['description']}\n"
            f"- **Requested By:** {sender}"
        )

    def _handle_desc(self, args: List[str], sender: str) -> str:
        if len(args) < 2:
            return (
                "**Usage:** `/desc <interface> <description>`\n"
                "*Example:* `/desc Loopback105 \"Assigned to Ticket 204\"`"
            )
        iface = args[0]
        desc = " ".join(args[1:])
        res = self.netconf.update_description(iface, desc)
        if not res.get("ok"):
            return f"**Description Update Failed:** {res.get('error')}"

        return (
            f"### Interface Description Updated (`{res['host']}`)\n"
            f"- **Interface:** `{res['interface']}`\n"
            f"- **New Description:** {res['description']}\n"
            f"- **Updated By:** {sender}"
        )

    def _handle_delete(self, args: List[str], sender: str) -> str:
        if len(args) != 2 or args[0].lower() != "loopback":
            return "**Usage:** `/delete loopback <id>`\n*Example:* `/delete loopback 105`"

        res = self.netconf.delete_loopback(args[1])
        if not res.get("ok"):
            return f"**Delete Failed:** {res.get('error')}"

        return (
            f"### Interface Removed (`{res['host']}`)\n"
            f"- **Interface:** `{res['interface']}` deleted via NETCONF.\n"
            f"- **Requested By:** {sender}"
        )

    def _handle_ping(self, args: List[str]) -> str:
        if len(args) != 1:
            return "**Usage:** `/ping <host_or_ip>`\n*Example:* `/ping 8.8.8.8`"

        res = self.ping_fn(args[0])
        if not res.get("ok"):
            return f"**Ping Error:** {res.get('error')}"

        status = "REACHABLE" if res.get("reachable") else "UNREACHABLE"
        latency = res.get("avg_ms") or "N/A"
        return (
            f"### Ping Result (`{res['host']}`)\n"
            f"- **Status:** `{status}`\n"
            f"- **Average Latency:** `{latency}`"
        )

    def _handle_subnet(self, args: List[str]) -> str:
        if len(args) != 1:
            return "**Usage:** `/subnet <cidr>`\n*Example:* `/subnet 192.168.10.0/26`"

        res = self.subnet_fn(args[0])
        if not res.get("ok"):
            return f"**Subnet Error:** {res.get('error')}"

        return (
            f"### Subnet Analysis (`{res['cidr']}`)\n"
            f"- **IP Version:** {res['version']}\n"
            f"- **Network:** `{res['network']}`\n"
            f"- **Subnet Mask:** `{res['netmask']}` (Wildcard: `{res['wildcard']}`)\n"
            f"- **Broadcast:** `{res['broadcast']}`\n"
            f"- **Usable Hosts:** `{res['usable_hosts']}` (`{res['host_range']}`)"
        )
