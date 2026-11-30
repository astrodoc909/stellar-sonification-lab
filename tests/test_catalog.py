import csv
import tempfile
import unittest
from pathlib import Path
from stellar_lab.catalog import prepare_catalog, filter_catalog, load_csv, export_csv


class CatalogTests(unittest.TestCase):
    def test_normalization_and_invalid_rows(self):
        rows = [{"x":"360","y":"20","z":"2"},{"x":"10","y":"95","z":"1"},{"x":"20","y":"0","z":"bad"}]
        self.assertEqual([s["ra"] for s in prepare_catalog(rows,"x","y","z")], [0])

    def test_row_number_survives_filtering(self):
        rows = [{"ra": "1", "dec": "0", "mag": "7"}, {"ra": "2", "dec": "0", "mag": "1"}]
        stars = prepare_catalog(rows, "ra", "dec", "mag")
        self.assertEqual(filter_catalog(stars)[0]["_catalog_row"], 2)

    def test_wraparound(self):
        stars = [{"ra":350,"dec":0,"mag":2},{"ra":5,"dec":0,"mag":2},{"ra":180,"dec":0,"mag":2}]
        self.assertEqual(len(filter_catalog(stars,ra_min=340,ra_max=10)),2)

    def test_magnitude(self):
        stars = [{"ra":1,"dec":0,"mag":2},{"ra":2,"dec":0,"mag":7}]
        self.assertEqual(len(filter_catalog(stars,mag_max=6)),1)

    def test_invalid_declination(self):
        with self.assertRaises(ValueError): filter_catalog([],dec_min=30,dec_max=-30)

    def test_distinct_columns(self):
        with self.assertRaises(ValueError): prepare_catalog([],"ra","ra","mag")

    def test_csv_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"test.csv"
            export_csv(p,[{"name":"Vega","ra":279,"dec":38,"mag":0}])
            columns,rows = load_csv(p)
            self.assertIn("ra",columns)
            self.assertEqual(rows[0]["name"],"Vega")


if __name__ == "__main__": unittest.main()
