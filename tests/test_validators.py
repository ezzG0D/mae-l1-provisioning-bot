"""Unit tests for input validation and sanitization."""

import unittest

from src.validators import (
    validate_cidr,
    validate_description,
    validate_host,
    validate_interface_name,
    validate_ipv4_address,
    validate_ipv4_mask,
    validate_loopback_id,
)


class ValidatorTests(unittest.TestCase):
    def test_valid_loopback_id(self):
        ok, val = validate_loopback_id("105")
        self.assertTrue(ok)
        self.assertEqual(val, 105)

    def test_loopback_id_out_of_safe_range(self):
        ok, msg = validate_loopback_id("0")
        self.assertFalse(ok)
        self.assertIn("outside the permitted L1 range", msg)

        ok2, _ = validate_loopback_id("1500")
        self.assertFalse(ok2)

    def test_loopback_id_non_numeric(self):
        ok, _ = validate_loopback_id("abc")
        self.assertFalse(ok)

    def test_valid_ipv4_and_invalid_ipv4(self):
        ok, ip = validate_ipv4_address("10.105.0.1")
        self.assertTrue(ok)
        self.assertEqual(ip, "10.105.0.1")

        self.assertFalse(validate_ipv4_address("999.1.1.1")[0])
        self.assertFalse(validate_ipv4_address("224.0.0.1")[0])  # multicast
        self.assertFalse(validate_ipv4_address("0.0.0.0")[0])  # unspecified

    def test_valid_mask(self):
        ok, mask = validate_ipv4_mask("255.255.255.255")
        self.assertTrue(ok)
        self.assertEqual(mask, "255.255.255.255")
        self.assertFalse(validate_ipv4_mask("255.0.255.0")[0])

    def test_interface_name(self):
        self.assertTrue(validate_interface_name("Loopback100")[0])
        self.assertTrue(validate_interface_name("GigabitEthernet1")[0])
        self.assertTrue(validate_interface_name("GigabitEthernet0/0/1")[0])
        self.assertFalse(validate_interface_name("Loopback100; reload")[0])

    def test_description_blocks_xml_injection(self):
        self.assertTrue(validate_description("L1-Ticket #204 (Branch A)")[0])
        self.assertFalse(validate_description("<script>bad</script>")[0])
        self.assertFalse(validate_description("   ")[0])

    def test_host_and_cidr(self):
        self.assertTrue(validate_host("8.8.8.8")[0])
        self.assertTrue(validate_host("router1.mae.local")[0])
        self.assertFalse(validate_host("-c 100 8.8.8.8")[0])
        self.assertFalse(validate_host("8.8.8.8; rm -rf /")[0])

        self.assertTrue(validate_cidr("192.168.10.0/26")[0])
        self.assertFalse(validate_cidr("not-a-cidr")[0])


if __name__ == "__main__":
    unittest.main()
