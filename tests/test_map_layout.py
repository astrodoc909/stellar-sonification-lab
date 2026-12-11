import unittest
import tkinter as tk
from pathlib import Path
from unittest.mock import patch
from app import StellarApp

class MapLayoutTests(unittest.TestCase):
    def test_catalog_does_not_resize_map(self):
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest('GUI display unavailable')
        self.addCleanup(root.destroy)
        app = StellarApp(root)
        def bounds():
            root.update()
            app.canvas.draw()
            return tuple(app.ax.bbox.bounds)
        catalog = Path(__file__).resolve().parents[1] / 'data/example_catalog.csv'
        with patch.object(app, 'confirm_discard', return_value=True), patch('app.messagebox.showinfo'), patch('app.messagebox.showwarning'), patch('app.messagebox.showerror') as error:
            for mode in ('2D Sky Map', '3D Celestial Sphere'):
                app.new_project()
                app.view_mode.set(mode)
                app.switch_view()
                before = bounds()
                with patch('app.filedialog.askopenfilename', return_value=str(catalog)) as dialog:
                    app.open_catalog()
                    self.assertIs(dialog.call_args.kwargs['parent'], root)
                self.assertEqual(len(app.selected), 199)
                self.assertEqual(before, bounds())
                error.assert_not_called()
