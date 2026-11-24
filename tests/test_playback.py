import os
import tempfile
import unittest
import wave
from stellar_lab.playback import events_for_stars, synthesize_wav

STARS = [dict(ra=180.0, dec=40, mag=3, bv=0.5), dict(ra=0.0, dec=20, mag=2, bv=-0.1)]

class PlaybackTests(unittest.TestCase):
    def test_event_order_and_timing(self):
        events = events_for_stars(STARS, 4, 'bv')
        self.assertEqual([e[0] for e in events], [0.0, 2.0])
    def test_both_timbres_make_wav(self):
        for timbre in ('Campane di vetro', 'Pad atmosferico', 'Campanelli'):
            with tempfile.TemporaryDirectory() as folder:
                path = os.path.join(folder, 'test.wav')
                self.assertEqual(synthesize_wav(path, STARS, 1, timbre, 'bv'), 2)
                with wave.open(path) as f:
                    self.assertEqual(f.getframerate(), 22050)
                    self.assertGreater(f.getnframes(), 22050)
    def test_invalid_timbre(self):
        with self.assertRaises(ValueError):
            synthesize_wav('unused.wav', STARS, 1, 'wrong')
