import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from app import StellarApp

class LoopGestureTests(unittest.TestCase):
    def test_click_toggles(self):
        app = Mock()
        app.loop_drag = ('move', .5, .2, .8)
        app._loop_moved = False
        app.loop_enabled.get.return_value = False
        StellarApp._seek_end(app, SimpleNamespace(x=50))
        app.loop_enabled.set.assert_called_once_with(True)
        app.loop_changed.assert_called_once()

    def test_drag_does_not_toggle(self):
        app = Mock()
        app.loop_drag = ('move', .5, .2, .8)
        app._loop_moved = True
        StellarApp._seek_end(app, SimpleNamespace(x=70))
        app.loop_enabled.set.assert_not_called()
        app.loop_changed.assert_called_once()

    def test_small_motion_does_not_edit(self):
        app = Mock()
        app.loop_drag = ('move', .5, .2, .8)
        app._loop_moved = False
        app._loop_press_x = 50
        StellarApp._seek_drag(app, SimpleNamespace(x=52))
        app.timeline.set.assert_not_called()
        self.assertFalse(app._loop_moved)
