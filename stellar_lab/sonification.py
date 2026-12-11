"""Dependency-free Standard MIDI File (format 0) sonification.

RA controls note onset in ascending order; B-V controls pitch; Vmag controls
velocity. Missing B-V produces middle C. MIDI is event data, not an audio file.
"""
import math
import struct


def _vlq(value):
    if value < 0:
        raise ValueError('Negative MIDI delta')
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


def midi_bytes(stars, duration, bv_column=None, pitch_mode=None, velocity_mode=None, time_mode=None, region=None):
    if not stars or not math.isfinite(duration) or duration <= 0:
        raise ValueError('Stars and a positive duration are required.')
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
    if region is not None:
        lo,hi = (round(t*960) for t in region)
        clipped = [events[0]]
        for on,off in zip(events[1::2],events[2::2]):
            if on[0] == hi == total and hi > lo:
                # Preserve the terminal scan event and its one-tick note.
                clipped.extend([(hi-lo,on[1],on[2]),(off[0]-lo,off[1],off[2])])
            elif on[0] < hi and off[0] > lo:
                clipped.extend([(max(on[0],lo)-lo,on[1],on[2]),(min(off[0],hi)-lo,off[1],off[2])])
        events = clipped
    events.sort(key=lambda e: (e[0], e[1]))
    track = bytearray()
    previous = 0
    for tick, _, event in events:
        track += _vlq(tick - previous) + event
        previous = tick
    track += _vlq(max(0, (hi-lo if region is not None else total)-previous)) + b'\xff\x2f\x00'
    header = b'MThd' + struct.pack('>IHHH', 6, 0, 1, ppq)
    return header + b'MTrk' + struct.pack('>I', len(track)) + track


def write_midi(path, stars, duration, bv_column=None, pitch_mode=None, velocity_mode=None, time_mode=None, region=None):
    data = midi_bytes(stars, duration, bv_column, pitch_mode, velocity_mode, time_mode, region)
    with open(path, 'wb') as stream:
        stream.write(data)
    if region is None:
        return len(stars)
    from .mapping import mapped_events, PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS
    mapped = mapped_events(stars, duration, bv_column, pitch_mode or PITCH_OPTIONS[0], velocity_mode or VELOCITY_OPTIONS[0], time_mode or TIME_OPTIONS[0])
    lo, hi = (round(t*960) for t in region)
    count = 0
    for i, (onset, *_rest) in enumerate(mapped):
        start = round(onset*960)
        next_start = round(mapped[i+1][0]*960) if i+1<len(mapped) else round(duration*960)
        length = max(1,min(240,next_start-start))
        count += (start < hi and start+length > lo) or (start == hi == round(duration*960) and hi > lo)
    return count


def musical_details(pitch, velocity):
    """Display mapped MIDI values using scientific pitch notation (C4 = 60)."""
    names = ('C', 'C♯', 'D', 'D♯', 'E', 'F', 'F♯', 'G', 'G♯', 'A', 'A♯', 'B')
    note = f'{names[pitch % 12]}{pitch // 12 - 1}'
    frequency = 440.0 * 2 ** ((pitch - 69) / 12.0)
    return f'MIDI note: {pitch} ({note})\nFrequency: {frequency:.2f} Hz\nMIDI velocity: {velocity}'
