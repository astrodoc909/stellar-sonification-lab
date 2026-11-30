import tempfile
import unittest
from pathlib import Path
from stellar_lab.catalog import load_catalog, identify_columns, prepare_catalog

class FormatTests(unittest.TestCase):
    def test_tsv(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'stars.tsv'
            p.write_text('ra\tdec\tmag\n12\t20\t3\n')
            self.assertEqual(load_catalog(p), (['ra','dec','mag'], [{'ra':'12','dec':'20','mag':'3'}]))

    def test_unsupported(self):
        with self.assertRaises(ValueError):
            load_catalog('stars.bin')

    def test_astropy_formats(self):
        try:
            from astropy.table import Table
            from astropy import units as u
        except ImportError:
            self.skipTest('Optional Astropy dependency not installed')
        with tempfile.TemporaryDirectory() as d:
            table = Table({'ra':[1.0], 'dec':[20.0], 'mag':[3.0]})
            table['ra'].unit = u.hourangle
            for suffix, fmt in [('fits','fits'),('vot','votable'),('ecsv','ascii.ecsv')]:
                p = Path(d)/('stars.'+suffix)
                output = table.copy()
                if fmt == "fits":
                    output["ra"].convert_unit_to(u.deg)
                elif fmt == "votable":
                    output["ra"].convert_unit_to(u.rad)
                output.write(p, format=fmt)
                cols, rows = load_catalog(p)
                self.assertEqual(cols, ['ra','dec','mag'])
                self.assertAlmostEqual(float(rows[0]['ra']),15.0)

    def test_hipparcos_columns(self):
        cols = ['recno', 'HIP', 'RAICRS', 'DEICRS', 'Vmag', 'B-V']
        matches = identify_columns(cols)
        self.assertEqual(matches, {'ra':'RAICRS','dec':'DEICRS','mag':'Vmag','bv':'B-V'})
        rows = [dict(zip(cols, ['1','2','12.5','-20','5.5','0.4']))]
        stars = prepare_catalog(rows, matches['ra'], matches['dec'], matches['mag'])
        self.assertEqual(len(stars), 1)
        self.assertEqual(stars[0]['ra'], 12.5)
        self.assertEqual(stars[0]['dec'], -20)
