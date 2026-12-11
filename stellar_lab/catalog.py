"""Catalog import, validation, selection and export (standard library only)."""
import csv
import math


def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) < 3:
            raise ValueError("CSV must contain at least three named columns.")
        return reader.fieldnames, list(reader)


def prepare_catalog(rows, ra_col, dec_col, mag_col):
    if not all((ra_col, dec_col, mag_col)):
        raise ValueError("Select RA, Dec and V magnitude columns.")
    validate_photometry(mag_col, None)
    if len({ra_col, dec_col, mag_col}) != 3:
        raise ValueError("Choose three different columns.")
    output = []
    for index, row in enumerate(rows, 1):
        try:
            ra = float(row[ra_col]); dec = float(row[dec_col]); mag = float(row[mag_col])
        except (ValueError, TypeError, KeyError):
            continue
        if not all(map(math.isfinite, (ra, dec, mag))) or not (0 <= ra <= 360 and -90 <= dec <= 90):
            continue
        star = dict(row)
        star.update(ra=ra % 360, dec=dec, mag=mag)
        star["_catalog_row"] = index
        output.append(star)
    return output


def filter_catalog(stars, ra_min=0, ra_max=360, dec_min=-90, dec_max=90, mag_max=6):
    if not (0 <= ra_min <= 360 and 0 <= ra_max <= 360):
        raise ValueError("Right ascension out of range.")
    if not (-90 <= dec_min <= dec_max <= 90):
        raise ValueError("Invalid declination range.")
    if ra_min <= ra_max:
        ra_match = lambda ra: ra_min <= ra <= ra_max
    else:
        ra_match = lambda ra: ra >= ra_min or ra <= ra_max
    return [s for s in stars if ra_match(s["ra"]) and dec_min <= s["dec"] <= dec_max and s["mag"] <= mag_max]


def export_csv(path, stars):
    if not stars:
        raise ValueError("No stars to export.")
    columns = [key for key in stars[0] if key != "_catalog_row"]
    with open(path, "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader(); writer.writerows(stars)


def load_catalog(path):
    """Read named scalar columns; preserve values as JSON-compatible strings."""
    from pathlib import Path
    suffix = Path(path).suffix.lower()
    if suffix == '.csv':
        return load_csv(path)
    if suffix == '.tsv':
        with open(path, newline='', encoding='utf-8-sig') as stream:
            reader = csv.DictReader(stream, delimiter='\t')
            if not reader.fieldnames or len(reader.fieldnames) < 3:
                raise ValueError('TSV must contain at least three named columns.')
            return reader.fieldnames, list(reader)
    formats = {'.fits': 'fits', '.fit': 'fits', '.fts': 'fits',
               '.vot': 'votable', '.votable': 'votable', '.xml': 'votable',
               '.ecsv': 'ascii.ecsv', '.txt': 'ascii', '.dat': 'ascii'}
    if suffix not in formats:
        raise ValueError('Unsupported catalog format: ' + suffix)
    try:
        from astropy.table import Table
    except ImportError as exc:
        raise ValueError('This format requires Astropy. Install it with: python3 -m pip install "astropy>=5.3,<6"') from exc
    try:
        table = Table.read(path, format=formats[suffix])
        import numpy as np
        from astropy import units as u
        columns = [name for name in table.colnames if table[name].ndim == 1]
        if len(columns) < 3:
            raise ValueError('Catalog must contain at least three scalar columns.')
        # Angular columns with explicit units are normalized to degrees.
        matches = identify_columns(columns)
        for name in columns:
            col = table[name]
            if name in (matches['ra'], matches['dec']) and col.unit is not None and not col.unit.is_equivalent(u.deg):
                raise ValueError(f"Coordinate column {name} has incompatible unit {col.unit}.")
            if col.unit is not None and col.unit.is_equivalent(u.deg):
                col.convert_unit_to(u.deg)
        rows = [{name: '' if np.ma.is_masked(row[name]) else str(row[name])
                 for name in columns} for row in table]
        return columns, rows
    except Exception as exc:
        raise ValueError(f'Unable to read astronomical table: {exc}') from exc


def identify_columns(columns):
    """Match common astronomical column names without positional fallback."""
    aliases = {'ra': ('ra', 'ra_deg', 'raicrs', 'radeg', 'raj2000', '_raj2000', 'right_ascension'),
               'dec': ('dec', 'de_deg', 'dec_deg', 'deicrs', 'dedeg', 'dej2000', '_dej2000', 'declination'),
               'mag': ('vmag', 'mag', 'magnitude'),
               'bv': ('bv', 'b-v', 'b_v', 'bminusv')}
    return {key: next((c for alias in names for c in columns if c.strip().lower() == alias), None)
            for key, names in aliases.items()}


def validate_photometry(mag_col, bv_col):
    """Reject known Gaia bands when used as Johnson V and B−V."""
    if mag_col.strip().lower() in ('phot_g_mean_mag', 'phot_bp_mean_mag', 'phot_rp_mean_mag'):
        raise ValueError('Gaia magnitudes are not Johnson V magnitude.')
    if bv_col and bv_col.strip().lower() in ('bp_rp', 'bp-rp', 'bp_g', 'g_rp'):
        raise ValueError('Gaia colour indices are not Johnson B−V.')
