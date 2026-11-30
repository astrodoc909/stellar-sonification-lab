"""Color categories are approximate B-V intervals, not calibrated colors."""
import math
from stellar_lab.visualization import bv_value

CATEGORIES = {
    'All colors': (None, None),
    'Blue (B−V < 0.0)': (None, 0.0),
    'Blue-white (0.0–0.3)': (0.0, 0.3),
    'Yellow-white (0.3–0.6)': (0.3, 0.6),
    'Yellow (0.6–0.9)': (0.6, 0.9),
    'Orange (0.9–1.4)': (0.9, 1.4),
    'Red (B−V ≥ 1.4)': (1.4, None),
    'Custom range': (None, None),
}

def filter_by_color(stars, bv_column, category='All colors', minimum=None, maximum=None):
    if category not in CATEGORIES:
        raise ValueError('Invalid color category.')
    if category == 'All colors':
        return list(stars)
    if not bv_column:
        raise ValueError('Select a B−V column to filter by color.')
    if category == 'Custom range':
        low, high = minimum, maximum
        if low is None or high is None or not all(math.isfinite(v) for v in (low, high)) or low > high:
            raise ValueError('Enter a valid B−V range (minimum ≤ maximum).')
        return [s for s in stars if (v := bv_value(s, bv_column)) is not None and low <= v <= high]
    low, high = CATEGORIES[category]
    return [s for s in stars if (v := bv_value(s, bv_column)) is not None
            and (low is None or v >= low) and (high is None or v < high)]
