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
        if star.get(key):
            return str(star[key])
    return 'Stella senza nome'


def display_colors(stars, bv_column, mode, uniform='#66aaff'):
    """Choose palette independently from astronomical catalog filtering."""
    if mode == 'Colore uniforme':
        return [uniform] * len(stars)
    if mode == 'Scala grigi':
        return ['#{0:02x}{0:02x}{0:02x}'.format(round(65 + 190 * i / max(1, len(stars)-1)))
                for i, _ in enumerate(stars)]
    if mode == 'Scala blu–rosso':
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
