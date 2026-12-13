import json
import unittest
from preflight import ROOT, matrix, measure, target


class Preflight(unittest.TestCase):
    def test_desktops(self):
        self.assertEqual(target("linuxmint", "22.3", "x86_64", "X-Cinnamon"), "mint-22.3")
        self.assertEqual(target("ubuntu", "24.04", "x86_64", "ubuntu:GNOME"), "ubuntu-24.04")
        for wrong in (("ubuntu", "24.04", "aarch64", "GNOME"),
                      ("ubuntu", "24.04", "x86_64", "KDE"),
                      ("debian", "13", "x86_64", "GNOME")):
            self.assertIsNone(target(*wrong))

    def test_complete_matrix(self):
        trace = json.loads((ROOT / "docs/engineering/trace.json").read_text())
        self.assertEqual(len(set(matrix(trace)["required_runs"])), 8)
        with self.assertRaises(ValueError):
            matrix(trace[:-1] + trace[:1])

    def test_percentile(self):
        self.assertTrue(measure([3000]*19+[4000], 3000)["within_limit"])
        self.assertFalse(measure([4000]*2+[3000]*18, 3000)["within_limit"])
        for bad in ([1]*19, [1]*19+[None], [1]*19+[-1]):
            with self.assertRaises(ValueError):
                measure(bad, 3000)
