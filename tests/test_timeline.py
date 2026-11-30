import unittest
from stellar_lab.timeline import snap_fraction, move_region, format_timecode

class TimelineTests(unittest.TestCase):
    def test_magnetic(self):
        self.assertEqual(snap_fraction(.204, 1000), .2)
        self.assertEqual(snap_fraction(.22, 1000), .22)
    def test_bypass(self):
        self.assertEqual(snap_fraction(.204, 1000, False), .204)
    def test_move(self):
        a,b = move_region(.1,.3,.104,1000)
        self.assertAlmostEqual(a,.2)
        self.assertAlmostEqual(b-a,.2)
    def test_bounds(self):
        a,b = move_region(.1,.3,2,1000)
        self.assertAlmostEqual(b,1)
        self.assertAlmostEqual(b-a,.2)

    def test_timecode(self):
        self.assertEqual(format_timecode(84.356), '01:24.356')
        self.assertEqual(format_timecode(59.9999), '01:00.000')
        self.assertEqual(format_timecode(-1), '00:00.000')
