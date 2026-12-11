import unittest
from unittest.mock import Mock
from matplotlib.figure import Figure
from app import StellarApp
from stellar_lab.mapping import TIME_OPTIONS

class FilterPlayheadTests(unittest.TestCase):
    def test_cache_reset_preserves_position(self):
        app = Mock(play_position=24., play_duration=60., render_generation=0,
                   audio_cache={}, offset_audio_path=None)
        StellarApp.stop(app, clear_cache=True, preserve_position=24., duration=60.)
        self.assertEqual(app.play_position, 24.)
        self.assertEqual(app.play_duration, 60.)
        app.timeline.set.assert_called_once_with(40.)
        app._clear_highlights.assert_called_once()

    def test_highlight_reset_uses_current_fraction(self):
        for sphere in (False, True):
            app = Mock(sphere=sphere, play_position=24., play_duration=60.)
            StellarApp._clear_highlights(app)
            app._update_play_line.assert_called_once_with(.4)

    def test_2d_line_created_at_preserved_position(self):
        app = Mock(sphere=False, play_line=None, _plot_axes=('Right Ascension (RA)', 'Declination (Dec)'))
        app.ax = Figure().add_subplot()
        app._mapping.return_value = (None, None, TIME_OPTIONS[0])
        StellarApp._update_play_line(app, .4)
        self.assertEqual(list(app.play_line.get_xdata()), [144., 144.])
