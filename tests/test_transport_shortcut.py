import unittest
from unittest.mock import Mock, patch
from app import StellarApp

class TransportTests(unittest.TestCase):
    def test_space_uses_transport(self):
        app = Mock()
        self.assertEqual(StellarApp._space_playback(app), 'break')
        app.toggle_playback.assert_called_once_with()

    def test_loop_restarts_at_start(self):
        app = Mock()
        app.loop_enabled.get.return_value = True
        app.loop_seconds.return_value = (2., 4.)
        app.play_duration = 10.
        StellarApp._repeat_loop(app)
        app._start_audio.assert_called_once_with(2.)

    def test_loop_end_schedules_restart(self):
        app = Mock()
        app.play_started = 10.
        app.play_position = 3.9
        app.play_duration = 10.
        app.loop_seconds.return_value = (2., 4.)
        app.loop_enabled.get.return_value = True
        app.player.poll.return_value = 0
        with patch('app.time.monotonic', return_value=14.):
            StellarApp._tick(app)
        app.root.after.assert_called_once_with(1, app._repeat_loop)
        app.pause.assert_not_called()

    def test_loop_toggle_does_not_restart_audio(self):
        app = Mock()
        app.play_started = 10.
        StellarApp.loop_changed(app)
        app.pause.assert_not_called()
        app.play.assert_not_called()
        app._start_audio.assert_not_called()
