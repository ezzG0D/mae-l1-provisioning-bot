"""Unit tests for Chatbot command routing and response formatting."""

import unittest
from unittest.mock import MagicMock

from src.command_router import CommandRouter


class CommandRouterTests(unittest.TestCase):
    def setUp(self):
        self.mock_netconf = MagicMock()
        self.mock_ping = MagicMock(
            return_value={"ok": True, "host": "8.8.8.8", "reachable": True, "avg_ms": "12 ms"}
        )
        self.router = CommandRouter(
            netconf_service=self.mock_netconf,
            ping_fn=self.mock_ping,
        )

    def test_ignores_non_command_chat(self):
        self.assertIsNone(self.router.handle_message("Hello team, good morning!"))

    def test_help_command(self):
        reply = self.router.handle_message("/help")
        self.assertIn("/provision loopback", reply)
        self.assertIn("/status", reply)

    def test_handles_bot_mention_prefix(self):
        reply = self.router.handle_message("@MaeL1Bot /help")
        self.assertIn("Available commands", reply)

    def test_status_command(self):
        self.mock_netconf.get_interfaces.return_value = {
            "ok": True,
            "host": "sandbox-iosxe",
            "interfaces": [
                {
                    "name": "Loopback105",
                    "description": "L1-Ticket-204",
                    "enabled": "true",
                    "ipv4": "10.105.0.1 (255.255.255.255)",
                }
            ],
        }
        reply = self.router.handle_message("/status")
        self.assertIn("Loopback105", reply)
        self.assertIn("UP", reply)

    def test_provision_loopback_command(self):
        self.mock_netconf.provision_loopback.return_value = {
            "ok": True,
            "host": "sandbox-iosxe",
            "interface": "Loopback105",
            "ip": "10.105.0.1",
            "netmask": "255.255.255.255",
            "description": "L1-Ticket-204",
        }
        reply = self.router.handle_message(
            '/provision loopback 105 10.105.0.1 "L1-Ticket-204"',
            sender="ezra@ust.edu.ph",
        )
        self.assertIn("Provisioning Successful", reply)
        self.assertIn("Loopback105", reply)
        self.mock_netconf.provision_loopback.assert_called_once_with(
            raw_loopback_id="105",
            raw_ip="10.105.0.1",
            raw_description="L1-Ticket-204",
        )

    def test_desc_command(self):
        self.mock_netconf.update_description.return_value = {
            "ok": True,
            "host": "sandbox-iosxe",
            "interface": "Loopback105",
            "description": "Ticket-300",
        }
        reply = self.router.handle_message('/desc Loopback105 "Ticket-300"')
        self.assertIn("Interface Description Updated", reply)

    def test_delete_loopback_command(self):
        self.mock_netconf.delete_loopback.return_value = {
            "ok": True,
            "host": "sandbox-iosxe",
            "interface": "Loopback105",
        }
        reply = self.router.handle_message("/delete loopback 105")
        self.assertIn("Interface Removed", reply)

    def test_ping_and_subnet_commands(self):
        ping_reply = self.router.handle_message("/ping 8.8.8.8")
        self.assertIn("REACHABLE", ping_reply)

        subnet_reply = self.router.handle_message("/subnet 192.168.10.0/26")
        self.assertIn("255.255.255.192", subnet_reply)
        self.assertIn("62", subnet_reply)

    def test_unknown_command(self):
        reply = self.router.handle_message("/reboot")
        self.assertIn("Unknown command", reply)


if __name__ == "__main__":
    unittest.main()
