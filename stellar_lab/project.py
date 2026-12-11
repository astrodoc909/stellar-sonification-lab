"""Portable, versioned JSON project files; no executable content."""
import math
import re
import json
import os
import tempfile
from pathlib import Path

from .catalog import prepare_catalog, filter_catalog, validate_photometry
from .color_filter import CATEGORIES, filter_by_color
from .mapping import PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS
from .playback import TIMBRES, LEGACY_TIMBRES
from .visualization import AXES

def load_project(path):
    with open(path, encoding='utf-8') as stream:
        data = json.load(stream)
    if not isinstance(data, dict) or data.get('format') != 'stellar-lab' or data.get('version') != 1:
        raise ValueError('Unsupported project format.')
    return data


def save_project(path, data):
    path = Path(path)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
            temp = stream.name
            json.dump(dict(data, format='stellar-lab', version=1), stream, ensure_ascii=False, allow_nan=False, indent=2)
        os.replace(temp, path)
    finally:
        if temp:
            Path(temp).unlink(missing_ok=True)


FIELD_KEYS = ('ra', 'dec', 'mag', 'bv')
FILTER_KEYS = ('ra_min', 'ra_max', 'dec_min', 'dec_max', 'mag_max')
OPTIONS = {
    'pitch': PITCH_OPTIONS, 'velocity': VELOCITY_OPTIONS, 'time': TIME_OPTIONS,
    'color_filter': tuple(CATEGORIES), 'x_axis': tuple(AXES), 'y_axis': tuple(AXES),
    'ra_direction': ('Ascending (0° → 360°)', 'Descending (360° → 0°)'),
    'color_mode': ('Astronomical (B−V)', 'Uniform color', 'Blue–red scale', 'Grayscale'),
    'background': ('Midnight blue', 'White', 'Black'),
    'size_mode': ('Proportional to brightness', 'Uniform'),
}

def validate_project(data):
    """Validate project settings independently of the graphical interface."""
    cols, rows, fields, values = (data[k] for k in ('columns', 'rows', 'fields', 'settings'))
    if not isinstance(cols, list) or len(cols) < 3 or not all(isinstance(c, str) for c in cols):
        raise ValueError('Invalid catalog columns.')
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError('Invalid catalog rows.')
    values.setdefault('x_axis', list(AXES)[0])
    values.setdefault('y_axis', list(AXES)[1])
    if set(fields) != set(FIELD_KEYS) or set(values) != set(FILTER_KEYS) | set(OPTIONS) | {'bv_min', 'bv_max', 'duration', 'timbre'}:
        raise ValueError('Invalid project settings.')
    for key, value in fields.items():
        if value not in cols and not (key == 'bv' and value == '(none)'):
            raise ValueError('Invalid column mapping.')
    for key in values:
        value = values[key]
        if not isinstance(value, str):
            raise ValueError('Invalid setting value.')
        if key in OPTIONS and value not in OPTIONS[key]:
            raise ValueError('Unknown setting option.')
    if values['timbre'] not in (*TIMBRES, *LEGACY_TIMBRES) or data['mode'] not in ('Basic', 'Advanced'):
        raise ValueError('Unknown project option.')
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', data['color']):
        raise ValueError('Invalid color.')
    if not (1 <= data['zoom'] <= 8 and .5 <= data['scale'] <= 2.5 and len(data['center']) == 2
            and all(math.isfinite(v) for v in data['center'])):
        raise ValueError('Invalid map view.')
    validate_photometry(fields['mag'], fields['bv'])
    stars = prepare_catalog(rows, fields['ra'], fields['dec'], fields['mag'])
    candidates = filter_catalog(stars, **{k: float(values[k].replace(',', '.')) for k in FILTER_KEYS})
    category = values['color_filter']
    low, high = (float(values[k].replace(',', '.')) for k in ('bv_min', 'bv_max')) if category == 'Custom range' else (None, None)
    filter_by_color(candidates, None if fields['bv'] == '(none)' else fields['bv'], category, low, high)
    if not 1 <= float(values['duration'].replace(',', '.')) <= 600:
        raise ValueError('Invalid duration.')
    if not isinstance(data['catalog_name'], str) or (data['focus'] is not None and not isinstance(data['focus'], int)):
        raise ValueError('Invalid catalog metadata.')


    region = data.get('loop_region', [0.,1.])
    if not isinstance(region, list) or len(region)!=2 or not 0 <= region[0] < region[1] <= 1 or not isinstance(data.get('loop_enabled',False),bool):
        raise ValueError('Invalid loop region.')
