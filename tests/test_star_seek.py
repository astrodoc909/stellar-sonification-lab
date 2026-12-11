import unittest
from unittest.mock import Mock
from app import StellarApp
from stellar_lab.mapping import PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS

class StarSeekTests(unittest.TestCase):
    def make_app(self, mode, active=False, loop=False):
        stars = [dict(ra=90., dec=0., mag=1., _catalog_row=1), dict(ra=180., dec=0., mag=2., _catalog_row=2)]
        app = Mock(selected=stars, play_started=1. if active else None, rendering=False, _applied_settings=())
        app.pending_snapshot.return_value = ()
        app._duration.return_value = 60.
        app._bv_column.return_value = None
        app._mapping.return_value = (PITCH_OPTIONS[0], VELOCITY_OPTIONS[0], mode)
        app.loop_enabled.get.return_value = loop
        app.loop_seconds.return_value = (10., 20.)
        return app, stars[1]

    def test_all_time_mappings(self):
        for mode in TIME_OPTIONS:
            app, star = self.make_app(mode)
            StellarApp._seek_to_star(app, app.selected[0])
            first = (15., 45., 0.)[TIME_OPTIONS.index(mode)]
            self.assertEqual(app.play_position, first)
            app._show_position.assert_called_once_with(first, seeking=True)
            app.play.assert_not_called()

    def test_resume_active(self):
        app, star = self.make_app(TIME_OPTIONS[0], True)
        StellarApp._seek_to_star(app, star)
        app.play.assert_called_once()

    def test_outside_loop_pauses(self):
        app, star = self.make_app(TIME_OPTIONS[0], True, True)
        StellarApp._seek_to_star(app, star)
        self.assertEqual(app.play_position, 30.)
        app.pause.assert_called_once()
        app.play.assert_not_called()

    def test_inside_loop_resumes(self):
        app, _ = self.make_app(TIME_OPTIONS[0], True, True)
        StellarApp._seek_to_star(app, app.selected[0])
        app.play.assert_called_once()
