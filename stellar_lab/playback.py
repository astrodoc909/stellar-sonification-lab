"""Audio WAV synthesis and time mapping; standard library only."""
import math
import struct
import wave
from .sonification import note_for_bv, velocity_for_mag
from .visualization import bv_value

SAMPLE_RATE = 22050

def events_for_stars(stars, duration, bv_column=None, pitch_mode=None, velocity_mode=None, time_mode=None):
    from .mapping import mapped_events, PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS
    return mapped_events(stars, duration, bv_column, pitch_mode or PITCH_OPTIONS[0],
                         velocity_mode or VELOCITY_OPTIONS[0], time_mode or TIME_OPTIONS[0])

def synthesize_wav(path, stars, duration, timbre='Campanelli', bv_column=None, pitch_mode=None, velocity_mode=None, time_mode=None):
    if timbre not in ('Campanelli', 'Campane di vetro', 'Pad atmosferico'):
        raise ValueError('Timbro sconosciuto')
    if not 1 <= duration <= 600:
        raise ValueError('Durata ammessa: 1–600 secondi')
    events = events_for_stars(stars, duration, bv_column, pitch_mode, velocity_mode, time_mode)
    # Vectorized note rendering: compute only the samples occupied by each
    # note, instead of evaluating every active oscillator for every sample.
    # NumPy is already installed as a Matplotlib dependency.
    import numpy as np
    rate = SAMPLE_RATE
    note_duration = 1.8 if timbre in ('Campanelli', 'Campane di vetro') else 2.2
    frames_total = int((duration + note_duration) * rate)
    mix = np.zeros(frames_total, dtype=np.float32)
    note_length = int(note_duration * rate)
    t = np.arange(note_length, dtype=np.float64) / rate
    if timbre in ('Campanelli', 'Campane di vetro'):
        envelope = 1.0 - np.exp(-t * 170.0)
        decay = [np.exp(-k*t) for k in (2.3, 5.2, 8.0, 12.0)]
    else:
        envelope = np.minimum(1.0, t / .22) * np.minimum(1.0, np.maximum(0.0, (note_duration-t)/.55)) * .60
    for start, pitch, velocity, star in events:
        idx = int(round(start * rate))
        length = min(note_length, frames_total-idx)
        if length <= 0:
            continue
        freq = 440.0 * 2 ** ((pitch - 69) / 12.0)
        phase = 2*np.pi*freq*t[:length]
        if timbre in ('Campanelli', 'Campane di vetro'):
            wave_value = (0.78*np.sin(phase)*decay[0][:length]
                          +0.32*np.sin(phase*2.71)*decay[1][:length]
                          +0.20*np.sin(phase*4.08)*decay[2][:length]
                          +0.12*np.sin(phase*5.43)*decay[3][:length])
        else:
            wave_value = np.sin(phase) + .28*np.sin(phase*2.0)
        mix[idx:idx+length] += (.20*(velocity/127.0)*envelope[:length]*wave_value).astype(np.float32)
    with wave.open(str(path), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(rate)
        for i in range(0, frames_total, 65536):
            segment = mix[i:i+65536]
            pcm = (np.tanh(segment) * 30000).astype('<i2')
            output.writeframesraw(pcm.tobytes())
    return len(events)
