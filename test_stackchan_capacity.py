"""Offline regression checks for generated StackChan battery information."""

import re
import unittest
from pathlib import Path

from stackchan_capacity import correct_stackchan_capacity


class StackChanCapacityTests(unittest.TestCase):
    def test_body_rating_and_diagram(self):
        page = 'USB-C\n- **Power**: USB-C interface and 700 mAh battery\nBattery["700mAh Battery"]'
        result = correct_stackchan_capacity("Hardware & Robot", page)
        self.assertEqual(result.count("550"), 2)
        self.assertEqual(correct_stackchan_capacity("Hardware & Robot", result), result)

    def test_no_changes_to_other_accessories_or_currents(self):
        page = 'Spare 700 mAh battery\nCurrent 500-700 mA\nBattery["700mAh Battery"]'
        self.assertEqual(correct_stackchan_capacity("Accessories", page), page)
        self.assertEqual(correct_stackchan_capacity("Power and Safety", page), page)

    def test_remove_old_estimates_only(self):
        table = (
            "| Operating Mode | Typical Current | Battery Life (700mAh) |\n"
            "|----------------|----------------|---------------------|\n"
            "| Deep sleep | ~5-10 mA | 70-140 hours |\n\nSources: [README.md:11-15]()"
        )
        page = "Before\n" + table + "\n\n| Other table | 1 |\n"
        result = correct_stackchan_capacity("Factory Firmware Features", page)
        self.assertIn("550 mAh", result)
        self.assertNotIn("70-140 hours", result)
        self.assertTrue(result.startswith("Before\n"))
        self.assertTrue(result.endswith("\n\n| Other table | 1 |\n"))
        self.assertEqual(correct_stackchan_capacity("Overview", page), page)

    def test_stored_pages_agree_with_rating(self):
        root = Path(__file__).resolve().parent / "StackChan"
        for name in (
            "Actuators and Output Devices", "Communication Interfaces", "CoreS3 Controller",
            "Factory Firmware Features", "Hardware & Robot", "Overview", "Power and Safety",
            "System Architecture",
        ):
            with self.subTest(page=name):
                text = (root / (name + ".md")).read_text(encoding="utf-8")
                self.assertRegex(text, re.compile(r"550\s*mAh", re.I))
                self.assertEqual(correct_stackchan_capacity(name, text), text)
