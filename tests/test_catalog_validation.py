import unittest
import tempfile
from pathlib import Path
from stellar_lab.catalog import identify_columns, prepare_catalog, validate_photometry, load_catalog


class ScientificCatalogTests(unittest.TestCase):
    def test_gaia_not_identified_as_johnson(self):
        self.assertEqual(identify_columns(['ra', 'dec', 'phot_g_mean_mag', 'bp_rp']),
                         dict(ra='ra', dec='dec', mag=None, bv=None))

    def test_prefer_vmag(self):
        self.assertEqual(identify_columns(['mag', 'Vmag'])['mag'], 'Vmag')

    def test_unknown_columns(self):
        self.assertEqual(identify_columns(['x', 'y', 'z']), dict.fromkeys(('ra', 'dec', 'mag', 'bv')))

    def test_missing_mapping(self):
        with self.assertRaises(ValueError):
            prepare_catalog([], 'ra', 'dec', '')

    def test_gaia_manual_magnitude(self):
        with self.assertRaises(ValueError):
            prepare_catalog([], 'ra', 'dec', 'phot_g_mean_mag')

    def test_gaia_manual_colour(self):
        with self.assertRaises(ValueError):
            validate_photometry('Vmag', 'BP_RP')

    def test_valid_johnson(self):
        validate_photometry('Vmag', 'B-V')
        validate_photometry('mag', None)

    def test_incompatible_coordinate_unit(self):
        try:
            from astropy.table import Table
            from astropy import units as u
        except ImportError:
            self.skipTest('Optional Astropy dependency not installed')
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'invalid.ecsv'
            table = Table({'ra': [1.0], 'dec': [20.0], 'Vmag': [3.0]})
            table['ra'].unit = u.m
            table.write(path, format='ascii.ecsv')
            with self.assertRaisesRegex(ValueError, 'incompatible unit'):
                load_catalog(path)
