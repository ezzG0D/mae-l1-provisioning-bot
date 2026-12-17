"""NETCONF network programmability service for Cisco IOS XE L1 provisioning."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

from src.validators import (
    validate_description,
    validate_interface_name,
    validate_ipv4_address,
    validate_ipv4_mask,
    validate_loopback_id,
)

IETF_INTERFACES_NS = "urn:ietf:params:xml:ns:yang:ietf-interfaces"
IETF_IP_NS = "urn:ietf:params:xml:ns:yang:ietf-ip"
IANA_IF_TYPE_NS = "urn:ietf:params:xml:ns:yang:iana-if-type"

INTERFACES_FILTER = f"""
<filter xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="{IETF_INTERFACES_NS}"/>
</filter>
""".strip()


def build_loopback_config_xml(
    loopback_id: int,
    ip_address: str,
    netmask: str = "255.255.255.255",
    description: str = "Provisioned by Mae Team L1 Bot",
) -> str:
    """Build an IETF-YANG NETCONF <config> payload to create/update a Loopback interface."""
    safe_desc = escape(description)
    return f"""
<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="{IETF_INTERFACES_NS}">
    <interface>
      <name>Loopback{loopback_id}</name>
      <description>{safe_desc}</description>
      <type xmlns:ianaift="{IANA_IF_TYPE_NS}">ianaift:softwareLoopback</type>
      <enabled>true</enabled>
      <ipv4 xmlns="{IETF_IP_NS}">
        <address>
          <ip>{ip_address}</ip>
          <netmask>{netmask}</netmask>
        </address>
      </ipv4>
    </interface>
  </interfaces>
</config>
""".strip()


def build_description_config_xml(interface_name: str, description: str) -> str:
    """Build an IETF-YANG NETCONF <config> payload to update an interface description."""
    safe_desc = escape(description)
    return f"""
<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="{IETF_INTERFACES_NS}">
    <interface>
      <name>{interface_name}</name>
      <description>{safe_desc}</description>
    </interface>
  </interfaces>
</config>
""".strip()


def build_delete_loopback_xml(loopback_id: int) -> str:
    """Build an IETF-YANG NETCONF <config> payload to delete a Loopback interface."""
    return f"""
<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="{IETF_INTERFACES_NS}">
    <interface xmlns:nc="urn:ietf:params:xml:ns:netconf:base:1.0" nc:operation="delete">
      <name>Loopback{loopback_id}</name>
    </interface>
  </interfaces>
</config>
""".strip()


def parse_interfaces_xml(xml_text: str) -> List[Dict[str, str]]:
    """Parse NETCONF <data> XML containing ietf-interfaces into a list of dicts."""
    root = ET.fromstring(xml_text)
    ns = {
        "if": IETF_INTERFACES_NS,
        "ip": IETF_IP_NS,
    }
    interfaces: List[Dict[str, str]] = []
    for iface in root.findall(".//if:interface", ns):
        name = iface.findtext("if:name", default="Unknown", namespaces=ns)
        desc = iface.findtext("if:description", default="-", namespaces=ns)
        enabled = iface.findtext("if:enabled", default="unknown", namespaces=ns)
        ipv4_addr = iface.findtext("ip:ipv4/ip:address/ip:ip", default="Unassigned", namespaces=ns)
        ipv4_mask = iface.findtext("ip:ipv4/ip:address/ip:netmask", default="", namespaces=ns)
        ip_display = f"{ipv4_addr} ({ipv4_mask})" if ipv4_mask else ipv4_addr
        interfaces.append(
            {
                "name": name,
                "description": desc,
                "enabled": enabled,
                "ipv4": ip_display,
            }
        )
    return interfaces


class NetconfService:
    """Wrapper around ncclient for Cisco IOS XE NETCONF operations."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        timeout: int = 30,
        connector: Optional[Any] = None,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.timeout = timeout
        self._connector = connector

    def _connect(self) -> Any:
        if self._connector is not None:
            return self._connector(
                host=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                hostkey_verify=False,
                device_params={"name": "iosxe"},
                timeout=self.timeout,
            )
        from ncclient import manager  # Imported lazily so offline tests run without ncclient

        return manager.connect(
            host=self.host,
            port=self.port,
            username=self.username,
            password=self.password,
            hostkey_verify=False,
            device_params={"name": "iosxe"},
            timeout=self.timeout,
        )

    def _apply_config(self, conn: Any, payload: str) -> None:
        """Apply NETCONF config via writable-running or candidate+commit automatically."""
        caps = getattr(conn, "server_capabilities", None)
        if caps and ":candidate" in caps and ":writable-running" not in caps:
            conn.edit_config(target="candidate", config=payload)
            conn.commit()
        else:
            conn.edit_config(target="running", config=payload)

    def get_interfaces(self) -> Dict[str, Any]:
        """Retrieve running interface configurations via NETCONF get_config."""
        try:
            with self._connect() as conn:
                reply = conn.get_config(source="running", filter=INTERFACES_FILTER)
                interfaces = parse_interfaces_xml(reply.xml)
            return {"ok": True, "host": self.host, "interfaces": interfaces}
        except Exception as exc:
            return {"ok": False, "host": self.host, "error": f"NETCONF query failed: {exc}"}

    def provision_loopback(
        self,
        raw_loopback_id: str,
        raw_ip: str,
        raw_mask: str = "255.255.255.255",
        raw_description: str = "Provisioned by Mae Team L1 Bot",
    ) -> Dict[str, Any]:
        """Validate inputs and provision a Loopback interface via NETCONF edit_config."""
        ok_id, lb_id = validate_loopback_id(raw_loopback_id)
        if not ok_id:
            return {"ok": False, "error": str(lb_id)}

        ok_ip, ip_addr = validate_ipv4_address(raw_ip)
        if not ok_ip:
            return {"ok": False, "error": ip_addr}

        ok_mask, mask = validate_ipv4_mask(raw_mask)
        if not ok_mask:
            return {"ok": False, "error": mask}

        ok_desc, desc = validate_description(raw_description)
        if not ok_desc:
            return {"ok": False, "error": desc}

        assert isinstance(lb_id, int)
        payload = build_loopback_config_xml(lb_id, ip_addr, mask, desc)
        try:
            with self._connect() as conn:
                self._apply_config(conn, payload)
            return {
                "ok": True,
                "host": self.host,
                "interface": f"Loopback{lb_id}",
                "ip": ip_addr,
                "netmask": mask,
                "description": desc,
            }
        except Exception as exc:
            return {"ok": False, "host": self.host, "error": f"NETCONF provisioning failed: {exc}"}

    def update_description(self, raw_interface: str, raw_description: str) -> Dict[str, Any]:
        """Update an interface description via NETCONF edit_config."""
        ok_if, iface = validate_interface_name(raw_interface)
        if not ok_if:
            return {"ok": False, "error": iface}

        ok_desc, desc = validate_description(raw_description)
        if not ok_desc:
            return {"ok": False, "error": desc}

        payload = build_description_config_xml(iface, desc)
        try:
            with self._connect() as conn:
                self._apply_config(conn, payload)
            return {
                "ok": True,
                "host": self.host,
                "interface": iface,
                "description": desc,
            }
        except Exception as exc:
            return {"ok": False, "host": self.host, "error": f"NETCONF update failed: {exc}"}

    def delete_loopback(self, raw_loopback_id: str) -> Dict[str, Any]:
        """Delete a provisioned Loopback interface within the safe L1 range."""
        ok_id, lb_id = validate_loopback_id(raw_loopback_id)
        if not ok_id:
            return {"ok": False, "error": str(lb_id)}

        assert isinstance(lb_id, int)
        payload = build_delete_loopback_xml(lb_id)
        try:
            with self._connect() as conn:
                self._apply_config(conn, payload)
            return {
                "ok": True,
                "host": self.host,
                "interface": f"Loopback{lb_id}",
            }
        except Exception as exc:
            return {"ok": False, "host": self.host, "error": f"NETCONF delete failed: {exc}"}
