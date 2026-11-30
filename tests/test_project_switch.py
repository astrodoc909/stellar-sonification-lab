import unittest
from unittest.mock import Mock, patch
from app import StellarApp

class ProjectSwitchTests(unittest.TestCase):
    def test_confirmation(self):
        app=Mock(rows=[1],saved_state={})
        app.project_state.return_value={'changed':True}
        for answer,saved,expected in [(False,False,True),(None,True,False),(True,True,True),(True,False,False)]:
            with self.subTest(answer=answer,saved=saved), patch('app.messagebox.askyesnocancel',return_value=answer):
                app.save_current_project.reset_mock()
                app.save_current_project.return_value=saved
                self.assertEqual(StellarApp.confirm_discard(app),expected)
                self.assertEqual(app.save_current_project.call_count,int(answer is True))
