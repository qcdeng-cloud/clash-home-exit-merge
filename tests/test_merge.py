import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from merge import build  # noqa: E402

AIRPORT = {
    "proxies": [
        {"name": "US Front 01", "type": "vless", "server": "a.example.com", "port": 443},
        {"name": "HK 01", "type": "ss", "server": "b.example.com", "port": 8388},
    ]
}
HOME = {
    "home_exits": [
        {
            "name": "US Home Exit (via US Front 01)",
            "front": "US Front 01",
            "proxy": {"type": "http", "server": "home.example.com", "port": 7173, "tls": True},
        }
    ]
}


class BuildTest(unittest.TestCase):
    def test_chain_first_and_dialer_set(self):
        cfg = build(AIRPORT, HOME, "")
        first = cfg["proxies"][0]
        self.assertEqual(first["name"], "US Home Exit (via US Front 01)")
        self.assertEqual(first["dialer-proxy"], "US Front 01")
        self.assertTrue(first["tls"])
        # Original airport nodes are preserved untouched after the chains.
        self.assertEqual([p["name"] for p in cfg["proxies"][1:]], ["US Front 01", "HK 01"])

    def test_ai_rules_point_at_chain(self):
        cfg = build(AIRPORT, HOME, "")
        self.assertIn(
            "DOMAIN-SUFFIX,claude.ai,US Home Exit (via US Front 01)", cfg["rules"]
        )
        self.assertEqual(cfg["rules"][-1], "MATCH,PROXY")

    def test_no_ai_route(self):
        cfg = build(AIRPORT, HOME, None)
        self.assertEqual(cfg["rules"], ["MATCH,PROXY"])

    def test_unknown_front_rejected(self):
        bad = {"home_exits": [{**HOME["home_exits"][0], "front": "Nope"}]}
        with self.assertRaises(ValueError):
            build(AIRPORT, bad, "")

    def test_name_collision_rejected(self):
        bad = {"home_exits": [{**HOME["home_exits"][0], "name": "HK 01"}]}
        with self.assertRaises(ValueError):
            build(AIRPORT, bad, "")


if __name__ == "__main__":
    unittest.main()
