import unittest
from unittest.mock import Mock
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from app import StellarApp
from stellar_lab.mapping import TIME_OPTIONS

class SphereLoopRenderTests(unittest.TestCase):
    def test_overlay_visible_and_rotates(self):
        fig = Figure(figsize=(4,4), dpi=100, facecolor='black')
        canvas = FigureCanvasAgg(fig)
        ax = fig.add_subplot(facecolor='black')
        ax.set(xlim=(-1.1,1.1), ylim=(-1.1,1.1), aspect='equal')
        ax.set_axis_off()
        app = Mock(sphere=True, fig=fig, ax=ax, sphere_angles=(35.,20.),
                   loop_region=(0.,.25), play_line=None, play_line_rear=None, play_glow=None)
        app._mapping.return_value = (None,None,TIME_OPTIONS[0])
        app.loop_enabled.get.return_value = True
        def render():
            canvas.draw()
            before = np.asarray(canvas.buffer_rgba()).copy()
            StellarApp._draw_playback_artists(app)
            after = np.asarray(canvas.buffer_rgba()).copy()
            return np.any(before != after, axis=2)
        first = render()
        self.assertGreater(first.sum(), 5000)
        app.sphere_angles = (125.,20.)
        second = render()
        self.assertGreater(np.count_nonzero(first != second), 1000)
        app.loop_enabled.get.return_value = False
        self.assertFalse(render().any())
