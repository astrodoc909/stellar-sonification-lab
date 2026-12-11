import unittest
from unittest.mock import Mock
from app import StellarApp

class RelativeSeekTests(unittest.TestCase):
    def make_app(self, position, active=False, loop=False):
        app = Mock(selected=[], play_position=position, play_started=1. if active else None, rendering=False)
        app._duration.return_value = 60.
        app.loop_enabled.get.return_value = loop
        app.loop_seconds.return_value = (10., 20.)
        return app

    def test_paused_forward(self):
        app = self.make_app(12.)
        StellarApp.skip_seconds(app, 5)
        app._show_position.assert_called_once_with(17., seeking=True)
        app.play.assert_not_called()

    def test_active_backward(self):
        app = self.make_app(12., True)
        StellarApp.skip_seconds(app, -5)
        self.assertEqual(app.play_position, 7.)
        app.play.assert_called_once()

    def test_loop_boundary(self):
        app = self.make_app(18., True, True)
        StellarApp.skip_seconds(app, 5)
        self.assertEqual(app.play_position, 20.)
        app.play.assert_not_called()
