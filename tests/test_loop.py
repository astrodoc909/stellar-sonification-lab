import unittest, tempfile, wave
from pathlib import Path
from stellar_lab.audio_transport import trimmed_wav
from stellar_lab.sonification import write_midi

class LoopTests(unittest.TestCase):
    def test_wav_crop(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'a.wav'
            with wave.open(str(source),'wb') as w:
                w.setparams((1,1,100,0,'NONE','not compressed'))
                w.writeframes(bytes(range(100)))
            cropped=Path(trimmed_wav(source,.2,.5))
            try:
                with wave.open(str(cropped),'rb') as w:
                    self.assertEqual(w.readframes(100),bytes(range(20,50)))
            finally: cropped.unlink()
    def test_midi_selection(self):
        stars=[{'ra':r,'dec':0,'mag':2} for r in (0,90,180,270)]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'a.mid'
            self.assertEqual(write_midi(path,stars,4,region=(.5,2.5)),2)
            self.assertTrue(path.read_bytes().startswith(b'MThd'))
