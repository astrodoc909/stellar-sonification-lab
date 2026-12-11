import unittest
from stellar_lab.visualization import AXES, axis_value, axis_bounds

class AxisTests(unittest.TestCase):
    def test_coordinates(self):
        star = {'ra': 120, 'dec': 30, 'mag': 2, 'color': '.5'}
        self.assertEqual([axis_value(star, a, 'color') for a in AXES], [120, 30, 2, .5])
    def test_missing_color(self):
        self.assertIsNone(axis_value({}, list(AXES)[3], None))
    def test_bounds(self):
        self.assertEqual(axis_bounds([], list(AXES)[0], None), (0, 360))
        low, high = axis_bounds([{'mag': 2}], list(AXES)[2], None)
        self.assertLess(low, 2)
        self.assertGreater(high, 2)
