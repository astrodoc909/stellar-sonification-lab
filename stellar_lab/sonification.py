"""Dependency-free Standard MIDI File (format 0) sonification.

RA controls note onset in ascending order; B-V controls pitch; Vmag controls
velocity. Missing B-V produces middle C. MIDI is event data, not an audio file.
"""
import math
import struct
from .visualization import bv_value


def _vlq(value):
    if value < 0:
        raise ValueError('Delta MIDI negativo')
    parts = [value & 127]
    value >>= 7
    while value:
        parts.insert(0, 128 | (value & 127))
        value >>= 7
    return bytes(parts)


def note_for_bv(bv):
    if bv is None:
        return 60
    return max(48, min(84, round(84 - (bv + .4) / 2.4 * 36)))


def velocity_for_mag(mag):
    return max(20, min(120, round(110 - 9 * mag)))


def midi_bytes(stars, duration, bv_column=None, pitch_mode=None, velocity_mode=None, time_mode=None):
    if not stars or not math.isfinite(duration) or duration <= 0:
        raise ValueError('Servono stelle e una durata positiva.')
    # 480 ticks per quarter, 120 BPM = 960 ticks/second.
    ppq = 480
    total = round(duration * 960)
    from .mapping import mapped_events, PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS
    mapped = mapped_events(stars, duration, bv_column, pitch_mode or PITCH_OPTIONS[0], velocity_mode or VELOCITY_OPTIONS[0], time_mode or TIME_OPTIONS[0])
    events = [(0, 0, bytes([0xC0, 11]))]  # GM Vibraphone, zero-based program 11
    for i, (onset, pitch, vel, star) in enumerate(mapped):
        start = round(onset * 960)
        next_start = round(mapped[i+1][0] * 960) if i+1 < len(mapped) else total
        length = max(1, min(240, next_start - start if next_start > start else 1))
        events.append((start, 2, bytes([0x90, pitch, vel])))
        events.append((start + length, 1, bytes([0x80, pitch, 0])))
    events.sort(key=lambda e: (e[0], e[1]))
    track = bytearray()
    previous = 0
    for tick, _, event in events:
        track += _vlq(tick - previous) + event
        previous = tick
    track += b'\x00\xff\x2f\x00'
    header = b'MThd' + struct.pack('>IHHH', 6, 0, 1, ppq)
    return header + b'MTrk' + struct.pack('>I', len(track)) + track


def write_midi(path, stars, duration, bv_column=None, pitch_mode=None, velocity_mode=None, time_mode=None):
    data = midi_bytes(stars, duration, bv_column, pitch_mode, velocity_mode, time_mode)
    with open(path, 'wb') as stream:
        stream.write(data)
    return len(stars)
