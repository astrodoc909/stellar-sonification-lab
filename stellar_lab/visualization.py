"""Pure functions for the astronomical scatter plot."""
import math


def marker_size(magnitude):
    """Area in points squared, proportional to relative flux, with display limits."""
    return max(9.0, min(180.0, 85.0 * 10 ** (-0.4 * magnitude)))


def bv_value(star, column):
    """Return a finite B-V index, or None when absent/invalid."""
    if not column:
        return None
    try:
        value = float(star[column])
    except (KeyError, TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def star_color(bv):
    """Approximate visual color classes; not a calibrated RGB conversion."""
    if bv is None:
        return '#c4cbd4'
    if bv < 0.0:
        return '#9cbcff'
    if bv < 0.4:
        return '#e2eaff'
    if bv < 0.8:
        return '#fff3d1'
    if bv < 1.3:
        return '#ffd49a'
    return '#ff9b79'


def star_label(star):
    for key in ('name', 'Name', 'NAME', 'source_id', 'designation', 'id'):
        value = star.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    if '_catalog_row' in star:
        return f"Star {star['_catalog_row']:03d}"
    return 'Unnamed star'


def display_colors(stars, bv_column, mode, uniform='#66aaff'):
    """Choose palette independently from astronomical catalog filtering."""
    if mode == 'Uniform color':
        return [uniform] * len(stars)
    if mode == 'Grayscale':
        return ['#{0:02x}{0:02x}{0:02x}'.format(round(65 + 190 * i / max(1, len(stars)-1)))
                for i, _ in enumerate(stars)]
    if mode == 'Blue–red scale':
        result = []
        for star in stars:
            bv = bv_value(star, bv_column)
            if bv is None:
                result.append('#c4cbd4')
            else:
                t = min(1., max(0., (bv + .4) / 2.4))
                result.append('#{:02x}{:02x}{:02x}'.format(round(40 + 215*t), 70, round(255 - 215*t)))
        return result
    return [star_color(bv_value(star, bv_column)) for star in stars]

AXES = {
    'Right Ascension (RA)': ('ra', 'Right ascension (°)'),
    'Declination (Dec)': ('dec', 'Declination (°)'),
    'Visual Magnitude (Vmag)': ('mag', 'Visual magnitude'),
    'Color Index (B−V)': ('bv', 'B−V color index'),
}


def axis_value(star, axis, bv_column):
    key = AXES[axis][0]
    return bv_value(star, bv_column) if key == 'bv' else star[key]


def axis_bounds(stars, axis, bv_column):
    key = AXES[axis][0]
    if key == 'ra':
        return 0., 360.
    if key == 'dec':
        return -90., 90.
    values = [v for star in stars if (v := axis_value(star, axis, bv_column)) is not None]
    if not values:
        return (0., 6.) if key == 'mag' else (-.4, 2.)
    low, high = min(values), max(values)
    margin = max(.1, (high - low) * .05)
    return low - margin, high + margin
