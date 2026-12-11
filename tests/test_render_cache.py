import unittest
from types import SimpleNamespace
from unittest.mock import patch
from app import StellarApp

class RenderCacheTests(unittest.TestCase):
    def test_reuse_and_invalidate(self):
        app = SimpleNamespace(sphere_angles=(35.,20.), _sphere_geometry=None, _earth_texture=object())
        with patch('app.earth_disk', side_effect=lambda *args: object()) as disk:
            first = StellarApp._sphere_render_geometry(app)
            second = StellarApp._sphere_render_geometry(app)
            self.assertIs(first[0], second[0])
            self.assertEqual(disk.call_count, 1)
            app.sphere_angles = (50.,20.)
            third = StellarApp._sphere_render_geometry(app)
            self.assertIsNot(first[0], third[0])
            self.assertEqual(disk.call_count, 2)
            self.assertEqual(app._sphere_geometry[0], (50.,20.))
