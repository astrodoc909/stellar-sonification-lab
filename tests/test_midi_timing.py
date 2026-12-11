import unittest, tempfile
from pathlib import Path
from stellar_lab.sonification import midi_bytes, write_midi
from stellar_lab.mapping import TIME_OPTIONS

def parse(data):
    pos=22; tick=0; notes=[]
    while pos<len(data):
        delta=0
        while True:
            b=data[pos];pos+=1;delta=(delta<<7)|(b&127)
            if b<128:break
        tick+=delta;status=data[pos];pos+=1
        if status==255:
            assert data[pos:pos+2]==b'\x2f\x00'
            return tick,notes
        if status==0xc0:pos+=1
        else:
            if status==0x90:notes.append(tick)
            pos+=2
    raise AssertionError('Missing end of track')

class MidiTiming(unittest.TestCase):
    stars=[dict(ra=r,dec=0,mag=2) for r in (0,90,180,270)]
    def test_full_duration(self):
        self.assertEqual(parse(midi_bytes(self.stars,60))[0],57600)
    def test_reverse_terminal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.mid'
            self.assertEqual(write_midi(p,self.stars,60,time_mode=TIME_OPTIONS[1],region=(0,60)),4)
            self.assertEqual(parse(p.read_bytes()),(57601,[14400,28800,43200,57600]))
    def test_internal_boundary_excluded(self):
        self.assertEqual(parse(midi_bytes(self.stars,60,region=(0,15))), (14400,[0]))
