import unittest
import tempfile
from pathlib import Path
from stellar_lab.project import load_project, save_project

class ProjectTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.sslproj'
            data = {'rows': [{'name': 'α', 'ra': '12'}], 'settings': {'duration': '60'}}
            save_project(path, data)
            self.assertEqual(load_project(path), dict(data, format='stellar-lab', version=1))
    def test_invalid_format(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.sslproj'
            path.write_text('{}')
            with self.assertRaises(ValueError):
                load_project(path)
    def test_failed_save_preserves_original(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.sslproj'
            save_project(path, {'value': 1})
            with self.assertRaises(ValueError):
                save_project(path, {'value': float('nan')})
            self.assertEqual(load_project(path)['value'], 1)

class ValidationTests(unittest.TestCase):
    def setUp(self):
        from stellar_lab.project import OPTIONS
        self.data = dict(columns=['RA','Dec','Mag'], rows=[{'RA':'12','Dec':'5','Mag':'2'}],
                         fields=dict(ra='RA', dec='Dec', mag='Mag', bv='(none)'),
                         settings=dict({k:v[0] for k,v in OPTIONS.items()}, ra_min='0', ra_max='360',
                                       dec_min='-90', dec_max='90', mag_max='6', bv_min='-0.4',
                                       bv_max='2', duration='60', timbre='Glass bells'),
                         color='#ffffff', zoom=1, scale=1, center=[180,0], mode='Basic',
                         catalog_name='test', focus=None)
    def test_valid(self):
        from stellar_lab.project import validate_project
        validate_project(self.data)
    def test_invalid_settings(self):
        from stellar_lab.project import validate_project
        for key, value in [('duration','0'), ('x_axis','unknown'), ('dec_min','-91'), ('timbre','unknown')]:
            with self.subTest(key=key):
                original = self.data['settings'][key]
                self.data['settings'][key] = value
                with self.assertRaises(ValueError):
                    validate_project(self.data)
                self.data['settings'][key] = original
    def test_legacy_axes(self):
        from stellar_lab.project import validate_project, OPTIONS
        del self.data['settings']['x_axis'], self.data['settings']['y_axis']
        validate_project(self.data)
        self.assertEqual(self.data['settings']['y_axis'], OPTIONS['y_axis'][1])
    def test_invalid_column(self):
        from stellar_lab.project import validate_project
        self.data['fields']['ra'] = 'missing'
        with self.assertRaises(ValueError):
            validate_project(self.data)
