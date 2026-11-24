import unittest
from stellar_lab.sonification import midi_bytes, note_for_bv, velocity_for_mag, _vlq
from stellar_lab.visualization import display_colors

class SonificationTests(unittest.TestCase):
    def test_header(self):
        data = midi_bytes([{'ra': 0., 'mag': 1., 'bv': 0.2}], 30, 'bv')
        self.assertTrue(data.startswith(b'MThd'))
        self.assertIn(b'MTrk', data)
    def test_bv_pitch(self):
        self.assertGreater(note_for_bv(-0.2), note_for_bv(1.5))
    def test_mag_velocity(self):
        self.assertGreater(velocity_for_mag(0), velocity_for_mag(5))
    def test_invalid_duration(self):
        with self.assertRaises(ValueError): midi_bytes([{'ra': 0, 'mag': 1}], 0)
    def test_vlq(self):
        self.assertEqual(_vlq(128), b'\x81\x00')
    def test_uniform_palette(self):
        self.assertEqual(display_colors([{}, {}], None, 'Colore uniforme', '#ff0000'), ['#ff0000'] * 2)
    def test_bv_palette(self):
        stars = [{'bv': '-0.2'}, {'bv': '1.5'}]
        self.assertNotEqual(*display_colors(stars, 'bv', 'Scala blu–rosso'))

if __name__ == '__main__': unittest.main()
