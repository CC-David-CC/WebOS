import unittest
from types import SimpleNamespace

from multidict import CIMultiDict

from webos_inference import public_client_ip


class ClientIPTest(unittest.TestCase):
    def test_only_accept_one_address_from_loopback_proxy(self):
        cases = (
            ("127.0.0.1", ["198.51.100.7"], "198.51.100.7"),
            ("::1", ["2001:db8::1"], "2001:db8::1"),
            ("127.0.0.1", ["::ffff:198.51.100.7"], "198.51.100.7"),
            ("198.51.100.22", ["198.51.100.7"], None),
            ("127.0.0.1", [], None),
            ("127.0.0.1", ["198.51.100.7", "198.51.100.8"], None),
            ("127.0.0.1", ["198.51.100.7, 198.51.100.8"], None),
            ("127.0.0.1", ["fe80::1%eth0"], None),
        )
        for peer, values, expected in cases:
            with self.subTest(peer=peer, values=values):
                headers = CIMultiDict(("X-Forwarded-For", value) for value in values)
                self.assertEqual(public_client_ip(SimpleNamespace(remote=peer, headers=headers)), expected)
