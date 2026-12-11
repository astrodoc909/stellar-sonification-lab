import unittest
from unittest.mock import Mock
from app import StellarApp


class ResetViewTests(unittest.TestCase):
    def test_sphere_reset(self):
        app = Mock(sphere=True, sphere_angles=(90., -40.), zoom_level=3., play_position=12.)
        StellarApp.reset_view(app)
        self.assertEqual(app.sphere_angles, (35., 20.))
        self.assertEqual(app.zoom_level, 1.)
        self.assertEqual(app.view_center, (0., 0.))
        self.assertEqual(app.play_position, 12.)
        app.redraw_view.assert_called_once()

    def test_map_reset(self):
        app = Mock(sphere=False, sphere_angles=(90., -40.))
        app._bounds.return_value = [(0., 360.), (-90., 90.)]
        StellarApp.reset_view(app)
        self.assertEqual(app.view_center, (180., 0.))
        self.assertEqual(app.sphere_angles, (90., -40.))
        app._apply_view_limits.assert_called_once()

    def test_defaults_visibility(self):
        app = Mock()
        app.mode.get.return_value = 'Basic'
        StellarApp.update_mode(app)
        app.reset_defaults_button.pack_forget.assert_called_once()
        app.mode.get.return_value = 'Advanced'
        StellarApp.update_mode(app)
        app.reset_defaults_button.pack.assert_called_once_with(fill='x', before=app.sonification_heading)
