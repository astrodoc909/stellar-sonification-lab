"""Vectorized WAV synthesis and time mapping."""
import wave

SAMPLE_RATE = 22050
TIMBRES = ('Nebula Ambient',)
LEGACY_TIMBRES = ('Bells', 'Glass bells', 'Atmospheric pad', 'Sine wave',
                  'Triangle wave', 'Square wave', 'Sawtooth wave')


def nebula_note(pitch, t):
    """Bright detuned oscillators with a slowly evolving harmonic envelope."""
    import numpy as np
    phase = 2*np.pi*440.0*2**((pitch-69)/12.0)*t
    envelope = (1-np.exp(-t/0.055))*np.exp(-t/0.48)
    envelope *= np.minimum(1, np.maximum(0, (1.8-t)/0.25))
    return envelope*(.34*np.sin(phase+.12*np.sin(2*np.pi*.7*t))
                     +.15*np.sin(phase*1.003)+.15*np.sin(phase*.997)
                     +.20*np.sin(2*phase+.16*np.sin(2*np.pi*.9*t))*np.exp(-t/0.85)
                     +.11*np.sin(3*phase)*np.exp(-t/0.60)
                     +.05*np.sin(4*phase)*np.exp(-t/0.22))


def events_for_stars(stars, duration, bv_column=None, pitch_mode=None, velocity_mode=None, time_mode=None):
    from .mapping import mapped_events, PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS
    return mapped_events(stars, duration, bv_column, pitch_mode or PITCH_OPTIONS[0],
                         velocity_mode or VELOCITY_OPTIONS[0], time_mode or TIME_OPTIONS[0])

def synthesize_wav(path, stars, duration, timbre=TIMBRES[0], bv_column=None, pitch_mode=None, velocity_mode=None, time_mode=None):
    events = events_for_stars(stars, duration, bv_column, pitch_mode, velocity_mode, time_mode)
    render_wav(path, events, duration, timbre)
    return len(events)

def render_wav(path, events, duration, timbre):
    if timbre not in TIMBRES:
        raise ValueError('Unknown timbre')
    if not 1 <= duration <= 600:
        raise ValueError('Allowed duration: 1–600 seconds')
    # Vectorized note rendering: compute only the samples occupied by each
    # note, instead of evaluating every active oscillator for every sample.
    # NumPy is already installed as a Matplotlib dependency.
    import numpy as np
    rate = SAMPLE_RATE
    note_duration = 1.8
    frames_total = int((duration + note_duration) * rate)
    mix = np.zeros(frames_total, dtype=np.float32)
    note_length = int(note_duration * rate)
    t = np.arange(note_length, dtype=np.float64) / rate
    note_cache = {}
    for start, pitch, velocity, star in events:
        idx = int(round(start * rate))
        length = min(note_length, frames_total-idx)
        if length <= 0:
            continue
        if pitch not in note_cache:
            note_cache[pitch] = nebula_note(pitch, t).astype(np.float32)
        mix[idx:idx+length] += (.20*velocity/127.0)*note_cache[pitch][:length]
    # Quiet diffuse echoes, applied once to the complete mix.
    dry = mix.copy()
    for delay, gain in ((.113,.13),(.197,.10),(.307,.075),(.419,.045)):
        shift = round(delay*rate)
        mix[shift:] += gain*dry[:-shift]
    with wave.open(str(path), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(rate)
        for i in range(0, frames_total, 65536):
            segment = mix[i:i+65536]
            pcm = (np.tanh(segment) * 30000).astype('<i2')
            output.writeframesraw(pcm.tobytes())
