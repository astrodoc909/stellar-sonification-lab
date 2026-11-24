"""Color categories are approximate B-V intervals, not calibrated colors."""
import math
from stellar_lab.visualization import bv_value

CATEGORIES = {
    'Tutti i colori': (None, None),
    'Blu (B−V < 0,0)': (None, 0.0),
    'Azzurro-bianco (0,0–0,3)': (0.0, 0.3),
    'Bianco-giallastro (0,3–0,6)': (0.3, 0.6),
    'Giallo (0,6–0,9)': (0.6, 0.9),
    'Arancione (0,9–1,4)': (0.9, 1.4),
    'Rosso (B−V ≥ 1,4)': (1.4, None),
    'Intervallo personalizzato': (None, None),
}

def filter_by_color(stars, bv_column, category='Tutti i colori', minimum=None, maximum=None):
    if category not in CATEGORIES:
        raise ValueError('Categoria cromatica non valida.')
    if category == 'Tutti i colori':
        return list(stars)
    if not bv_column:
        raise ValueError('Seleziona una colonna B−V per filtrare per colore.')
    if category == 'Intervallo personalizzato':
        low, high = minimum, maximum
        if low is None or high is None or not all(math.isfinite(v) for v in (low, high)) or low > high:
            raise ValueError('Inserisci un intervallo B−V valido (minimo ≤ massimo).')
        return [s for s in stars if (v := bv_value(s, bv_column)) is not None and low <= v <= high]
    low, high = CATEGORIES[category]
    return [s for s in stars if (v := bv_value(s, bv_column)) is not None
            and (low is None or v >= low) and (high is None or v < high)]
