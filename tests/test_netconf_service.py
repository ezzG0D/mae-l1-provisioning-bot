"""Offline mocked unit tests for NETCONF network programmability service."""

import unittest
from unittest.mock import MagicMock

from src.netconf_service import (
    NetconfService,
    build_delete_loopback_xml,
    build_description_config_xml,
    build_loopback_config_xml,
    parse_interfaces_xml,
)

SAMPLE_INTERFACES_XML = """
<rpc-reply xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <data>
    <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
      <interface>
        <name>GigabitEthernet1</name>
        <description>MANAGEMENT</description>
        <enabled>true</enabled>
        <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
          <address>
            <ip>10.10.20.48</ip>
            <netmask>255.255.255.0</netmask>
          </address>
        </ipv4>
      </interface>
      <interface>
        <name>Loopback105</name>
        <description>L1-Ticket-204</description>
        <enabled>true</enabled>
        <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
          <address>
            <ip>10.105.0.1</ip>
            <netmask>255.255.255.255</netmask>
          </address>
        </ipv4>
      </interface>
    </interfaces>
  </data>
</rpc-reply>
""".strip()


class NetconfServiceTests(unittest.TestCase):
    def _make_mock_connector(self, reply_xml: str = SAMPLE_INTERFACES_XML):
        mock_conn = MagicMock()
        mock_reply = MagicMock()
        mock_reply.xml = reply_xml
        mock_conn.get_config.return_value = mock_reply
        mock_conn.__enter__.return_value = mock_conn
        mock_conn.__exit__.return_value = None

        connector = MagicMock(return_value=mock_conn)
        return connector, mock_conn

    def test_parse_interfaces_xml(self):
        parsed = parse_interfaces_xml(SAMPLE_INTERFACES_XML)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["name"], "GigabitEthernet1")
        self.assertEqual(parsed[1]["name"], "Loopback105")
        self.assertIn("10.105.0.1", parsed[1]["ipv4"])

    def test_build_xml_payloads(self):
        lb_xml = build_loopback_config_xml(105, "10.105.0.1", "255.255.255.255", "Ticket 204")
        self.assertIn("<name>Loopback105</name>", lb_xml)
        self.assertIn("<ip>10.105.0.1</ip>", lb_xml)

        desc_xml = build_description_config_xml("Loopback105", "Updated Desc")
        self.assertIn("<description>Updated Desc</description>", desc_xml)

        del_xml = build_delete_loopback_xml(105)
        self.assertIn('nc:operation="delete"', del_xml)
        self.assertIn("<name>Loopback105</name>", del_xml)

    def test_get_interfaces_success(self):
        connector, mock_conn = self._make_mock_connector()
        svc = NetconfService("router.local", 830, "dev", "pass", connector=connector)
        res = svc.get_interfaces()

        self.assertTrue(res["ok"])
        self.assertEqual(len(res["interfaces"]), 2)
        mock_conn.get_config.assert_called_once()

    def test_provision_loopback_success(self):
        connector, mock_conn = self._make_mock_connector()
        svc = NetconfService("router.local", 830, "dev", "pass", connector=connector)
        res = svc.provision_loopback("105", "10.105.0.1", raw_description="L1-Ticket-204")

        self.assertTrue(res["ok"])
        self.assertEqual(res["interface"], "Loopback105")
        mock_conn.edit_config.assert_called_once()

    def test_provision_loopback_rejects_unsafe_id(self):
        connector, mock_conn = self._make_mock_connector()
        svc = NetconfService("router.local", 830, "dev", "pass", connector=connector)
        res = svc.provision_loopback("0", "10.0.0.1")

        self.assertFalse(res["ok"])
        mock_conn.edit_config.assert_not_called()

    def test_update_description_success(self):
        connector, mock_conn = self._make_mock_connector()
        svc = NetconfService("router.local", 830, "dev", "pass", connector=connector)
        res = svc.update_description("Loopback105", "Ticket-999")

        self.assertTrue(res["ok"])
        mock_conn.edit_config.assert_called_once()

    def test_delete_loopback_success(self):
        connector, mock_conn = self._make_mock_connector()
        svc = NetconfService("router.local", 830, "dev", "pass", connector=connector)
        res = svc.delete_loopback("105")

        self.assertTrue(res["ok"])
        self.assertEqual(res["interface"], "Loopback105")
        mock_conn.edit_config.assert_called_once()

    def test_connection_error_handled_gracefully(self):
        failing_connector = MagicMock(side_effect=TimeoutError("Sandbox unreachable"))
        svc = NetconfService("router.local", 830, "dev", "pass", connector=failing_connector)
        res = svc.get_interfaces()

        self.assertFalse(res["ok"])
        self.assertIn("Sandbox unreachable", res["error"])


if __name__ == "__main__":
    unittest.main()
