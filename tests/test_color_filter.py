import unittest
from stellar_lab.color_filter import filter_by_color

class TestColorFilter(unittest.TestCase):
    def setUp(self):
        self.stars = [{'bv': '-0.2'}, {'bv': '0.2'}, {'bv': '0.5'}, {'bv': '0.7'}, {'bv': '1.1'}, {'bv': '1.6'}, {'bv': ''}]
    def test_all(self):
        self.assertEqual(len(filter_by_color(self.stars, 'bv')), 7)
    def test_blue(self):
        self.assertEqual(len(filter_by_color(self.stars, 'bv', 'Blu (B−V < 0,0)')), 1)
    def test_red(self):
        self.assertEqual(len(filter_by_color(self.stars, 'bv', 'Rosso (B−V ≥ 1,4)')), 1)
    def test_custom(self):
        self.assertEqual(len(filter_by_color(self.stars, 'bv', 'Intervallo personalizzato', 0.2, 0.7)), 3)
    def test_missing_bv(self):
        with self.assertRaises(ValueError): filter_by_color(self.stars, None, 'Rosso (B−V ≥ 1,4)')
    def test_invalid_range(self):
        with self.assertRaises(ValueError): filter_by_color(self.stars, 'bv', 'Intervallo personalizzato', 2, 1)
