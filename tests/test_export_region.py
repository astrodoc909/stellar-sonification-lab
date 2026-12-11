import unittest
from unittest.mock import Mock, patch
from app import StellarApp

class ExportRegionTests(unittest.TestCase):
    def test_loop_off_skips_prompt(self):
        app = Mock()
        app.loop_enabled.get.return_value = False
        with patch('app.messagebox.askyesnocancel') as prompt:
            self.assertEqual(StellarApp.export_region(app, 60), (False, None))
            prompt.assert_not_called()
            app.loop_seconds.assert_not_called()

    def test_loop_on_choices(self):
        app = Mock()
        app.loop_enabled.get.return_value = True
        app.loop_seconds.return_value = (10, 20)
        for answer, region in [(True, (10, 20)), (False, None), (None, None)]:
            with self.subTest(answer=answer), patch('app.messagebox.askyesnocancel', return_value=answer) as prompt:
                app.loop_seconds.reset_mock()
                self.assertEqual(StellarApp.export_region(app, 60), (answer, region))
                prompt.assert_called_once()
                if answer:
                    app.loop_seconds.assert_called_once_with(60)
                else:
                    app.loop_seconds.assert_not_called()
