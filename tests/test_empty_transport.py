import unittest
from unittest.mock import Mock, patch
from app import StellarApp

class EmptyTransportTests(unittest.TestCase):
    def test_empty_play_starts_clock(self):
        app = Mock(selected=[], rows=[], rendering=False, play_started=None, play_position=0.)
        app._duration.return_value = 60.
        StellarApp.play(app)
        app._start_audio.assert_called_once_with(0.)
        self.assertEqual(app.play_events, [])

    def test_silent_loop_repeats(self):
        app = Mock(player=None, play_started=10., play_duration=60., play_position=3.9)
        app.loop_enabled.get.return_value = True
        app.loop_seconds.return_value = (2., 4.)
        with patch('app.time.monotonic', return_value=14.):
            StellarApp._tick(app)
        app.root.after.assert_called_once_with(1, app._repeat_loop)

    def test_silent_pause(self):
        app = Mock(player=None, play_started=10., play_duration=60., rendering=False)
        with patch('app.time.monotonic', return_value=12.):
            StellarApp.pause(app)
        self.assertEqual(app.play_position, 2.)
        self.assertIsNone(app.play_started)
