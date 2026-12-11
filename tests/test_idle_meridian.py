import unittest
from unittest.mock import Mock
from matplotlib.figure import Figure
from app import StellarApp
from stellar_lab.mapping import TIME_OPTIONS

class IdleMeridianTests(unittest.TestCase):
    def test_meridian_without_playback(self):
        app = Mock(play_line=None, play_line_rear=None, sphere_angles=(35.,20.))
        app.ax = Figure().add_subplot()
        app._mapping.return_value = (None,None,TIME_OPTIONS[0])
        StellarApp._update_sphere_meridian(app, 0.)
        self.assertTrue(app.play_line.get_visible())
        self.assertTrue(app.play_line_rear.get_visible())
        self.assertEqual(app.play_line_rear.get_linestyle(), '--')
        old = list(app.play_line.get_xdata())
        StellarApp._update_sphere_meridian(app, .25)
        self.assertNotEqual(old, list(app.play_line.get_xdata()))
        app._mapping.return_value = (None,None,TIME_OPTIONS[2])
        StellarApp._update_sphere_meridian(app, .25)
        self.assertFalse(app.play_line.get_visible())
        self.assertFalse(app.play_line_rear.get_visible())
