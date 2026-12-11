"""Normalized ruler snapping, independent of the GUI and catalog."""
TICK_COUNT = 20


def snap_fraction(value, width, enabled=True):
    """Snap within six pixels of a visible ruler tick."""
    value = max(0., min(1., value))
    tick = round(value * TICK_COUNT) / TICK_COUNT
    return tick if enabled and abs(tick-value)*max(1,width) <= 6 else value


def move_region(a, b, delta, width, enabled=True):
    """Move both endpoints together, snapping the nearest edge."""
    delta = max(-a, min(1-b, delta))
    left, right = a+delta, b+delta
    offsets = [snap_fraction(v, width, enabled)-v for v in (left,right)]
    candidates = [d for d in offsets if d and -left <= d <= 1-right]
    correction = min(candidates, key=abs) if candidates else 0.
    return left+correction, right+correction


def format_timecode(seconds):
    """Format a nonnegative position as minutes, seconds and milliseconds."""
    milliseconds = round(max(0., seconds) * 1000)
    minutes, remainder = divmod(milliseconds, 60000)
    seconds, milliseconds = divmod(remainder, 1000)
    return f'{minutes:02d}:{seconds:02d}.{milliseconds:03d}'
