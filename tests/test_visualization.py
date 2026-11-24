import unittest
from stellar_lab.visualization import marker_size, bv_value, star_color, star_label

class VisualizationTests(unittest.TestCase):
    def test_bright_stars_are_larger(self):
        self.assertGreater(marker_size(0), marker_size(3))
    def test_size_is_bounded(self):
        self.assertEqual(marker_size(-10), 180)
        self.assertEqual(marker_size(30), 9)
    def test_missing_bv(self):
        self.assertIsNone(bv_value({'bv': ''}, 'bv'))
        self.assertIsNone(bv_value({'mag': 1}, None))
    def test_color_classes(self):
        self.assertNotEqual(star_color(-0.2), star_color(1.6))
        self.assertEqual(star_color(None), '#c4cbd4')
    def test_name(self):
        self.assertEqual(star_label({'name': 'Vega'}), 'Vega')
        self.assertEqual(star_label({}), 'Stella senza nome')

if __name__ == '__main__':
    unittest.main()
