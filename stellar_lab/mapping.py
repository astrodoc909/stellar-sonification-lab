"""Configurable, deterministic mappings from astronomical data to sound."""
import math
from .visualization import bv_value
from .sonification import note_for_bv, velocity_for_mag

PITCH_OPTIONS = ('B−V → altezza', 'Magnitudine → altezza', 'Nota fissa (Do4)')
VELOCITY_OPTIONS = ('Magnitudine → intensità', 'B−V → intensità', 'Intensità fissa')
TIME_OPTIONS = ('RA crescente → tempo', 'RA decrescente → tempo', 'Stelle equidistanti → tempo')

def mapped_events(stars, duration, bv_column=None, pitch_mode=PITCH_OPTIONS[0], velocity_mode=VELOCITY_OPTIONS[0], time_mode=TIME_OPTIONS[0]):
    if not stars or not math.isfinite(duration) or duration <= 0:
        raise ValueError('Servono stelle e una durata positiva.')
    if pitch_mode not in PITCH_OPTIONS or velocity_mode not in VELOCITY_OPTIONS or time_mode not in TIME_OPTIONS:
        raise ValueError('Mappatura sonora non riconosciuta.')
    descending = time_mode == TIME_OPTIONS[1]
    ordered = sorted(stars, key=lambda s: s['ra'], reverse=descending)
    events = []
    for i, star in enumerate(ordered):
        bv = bv_value(star, bv_column)
        if time_mode == TIME_OPTIONS[2]:
            start = i * duration / len(ordered)
        else:
            start = (360.0 - star['ra'] if descending else star['ra']) * duration / 360.0
        if pitch_mode == PITCH_OPTIONS[0]:
            pitch = note_for_bv(bv)
        elif pitch_mode == PITCH_OPTIONS[1]:
            pitch = max(48, min(84, round(84 - 6 * star['mag'])))
        else:
            pitch = 60
        if velocity_mode == VELOCITY_OPTIONS[0]:
            velocity = velocity_for_mag(star['mag'])
        elif velocity_mode == VELOCITY_OPTIONS[1]:
            velocity = 80 if bv is None else max(20, min(120, round(110 - 35 * (bv + .4))))
        else:
            velocity = 90
        events.append((max(0., min(duration, start)), pitch, velocity, star))
    return events
