import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch, Mock
from stellar_lab.audio_transport import trimmed_wav, start_player, stop_player


class AudioTransportTests(unittest.TestCase):
    def test_trim_preserves_samples_and_format(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'source.wav'
            samples = bytes(range(20))
            with wave.open(str(source), 'wb') as f:
                f.setparams((1, 2, 10, 0, 'NONE', 'not compressed'))
                f.writeframes(samples)
            path = trimmed_wav(source, .3)
            try:
                with wave.open(path, 'rb') as f:
                    self.assertEqual(f.getframerate(), 10)
                    self.assertEqual(f.getsampwidth(), 2)
                    self.assertEqual(f.readframes(100), samples[6:])
            finally:
                Path(path).unlink()

    def test_negative_offset(self):
        with self.assertRaises(ValueError):
            trimmed_wav('unused', -1)

    @patch('stellar_lab.audio_transport.subprocess.Popen')
    def test_start(self, popen):
        self.assertIs(start_player('sound.wav'), popen.return_value)
        self.assertEqual(popen.call_args.args[0], ['afplay', 'sound.wav'])

    @patch('stellar_lab.audio_transport.threading.Thread')
    def test_stop(self, thread):
        process = Mock()
        process.poll.return_value = None
        stop_player(process)
        process.terminate.assert_called_once()
        thread.return_value.start.assert_called_once()
        thread.call_args.kwargs['target']()
        process.wait.assert_called_once_with(timeout=1.0)

    def test_stop_finished(self):
        process = Mock()
        process.poll.return_value = 0
        stop_player(process)
        process.terminate.assert_not_called()
        stop_player(None)
