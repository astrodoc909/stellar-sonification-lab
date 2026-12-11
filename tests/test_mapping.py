import unittest
from stellar_lab.mapping import mapped_events, PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS
from stellar_lab.playback import events_for_stars
from stellar_lab.sonification import midi_bytes

STARS = [dict(ra=10., dec=20., mag=1., bv=-0.2), dict(ra=300., dec=40., mag=5., bv=1.5)]
class MappingTests(unittest.TestCase):
    def test_pitch_bv(self):
        a = mapped_events(STARS, 60, 'bv')
        self.assertGreater(a[0][1], a[1][1])
    def test_pitch_magnitude(self):
        a = mapped_events(STARS, 60, 'bv', PITCH_OPTIONS[1])
        self.assertGreater(a[0][1], a[1][1])
    def test_fixed_pitch(self):
        self.assertEqual([e[1] for e in mapped_events(STARS, 60, 'bv', PITCH_OPTIONS[2])], [60,60])
    def test_velocity_bv(self):
        a = mapped_events(STARS, 60, 'bv', velocity_mode=VELOCITY_OPTIONS[1])
        self.assertGreater(a[0][2], a[1][2])
    def test_fixed_velocity(self):
        self.assertEqual([e[2] for e in mapped_events(STARS, 60, 'bv', velocity_mode=VELOCITY_OPTIONS[2])], [90,90])
    def test_reverse_time(self):
        a = mapped_events(STARS, 60, 'bv', time_mode=TIME_OPTIONS[1])
        self.assertEqual(a[0][3]['ra'], 300.)
        self.assertAlmostEqual(a[0][0], 10.)
    def test_equal_time(self):
        a = mapped_events(STARS, 60, 'bv', time_mode=TIME_OPTIONS[2])
        self.assertEqual([e[0] for e in a], [0., 30.])
    def test_audio_midi_consistency(self):
        a = events_for_stars(STARS, 60, 'bv', PITCH_OPTIONS[1], VELOCITY_OPTIONS[2], TIME_OPTIONS[1])
        self.assertEqual([e[1] for e in a], [54, 78])
        self.assertTrue(midi_bytes(STARS, 60, 'bv', PITCH_OPTIONS[1], VELOCITY_OPTIONS[2], TIME_OPTIONS[1]).startswith(b'MThd'))
    def test_invalid_mode(self):
        with self.assertRaises(ValueError): mapped_events(STARS, 60, pitch_mode='invalid')
