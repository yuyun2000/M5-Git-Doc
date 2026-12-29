import unittest

from qmp6988_altitude import add_altitude_guide


class QMP6988AltitudeTest(unittest.TestCase):
    def test_stale_pages_are_updated_once(self):
        for name, heading in [
            ("QMP6988 (Barometric Pressure)", "## Class Architecture"),
            ("ENV3 (ENVIII - Composite Unit)", "## Component Access Patterns"),
            ("API Reference", "### QMP6988/BMP280 - Use Case Presets"),
        ]:
            with self.subTest(name=name):
                source = f"# {name}\n\n{heading}\n\nOriginal paragraph"
                result = add_altitude_guide(name, source)
                for marker in ("1.7.0", "setAltitudeReference()", "relativeAltitude()", "altitude(sea_level_pa)"):
                    self.assertIn(marker, result)
                self.assertTrue(result.endswith("Original paragraph"))
                self.assertEqual(add_altitude_guide(name, result), result)

    def test_current_upstream_text_is_preserved(self):
        body = "# Updated\n\n## Class Architecture\n\nSee setAltitudeReference()."
        self.assertEqual(add_altitude_guide("QMP6988 (Barometric Pressure)", body), body)

    def test_unrecognized_heading_or_page_is_preserved(self):
        body = "# Updated\n\n## Class Architecture\n\n## Class Architecture\n"
        self.assertEqual(add_altitude_guide("QMP6988 (Barometric Pressure)", body), body)
        self.assertEqual(add_altitude_guide("ENV3 (ENVIII - Composite Unit)", body), body)
        self.assertEqual(add_altitude_guide("Different page", "# Title\n## Class Architecture\n"),
                         "# Title\n## Class Architecture\n")
