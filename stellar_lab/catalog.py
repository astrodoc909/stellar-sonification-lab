"""Catalog import, validation, selection and export (standard library only)."""
import csv
import math


def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) < 3:
            raise ValueError("Il CSV deve avere almeno tre colonne con intestazione.")
        return reader.fieldnames, list(reader)


def prepare_catalog(rows, ra_col, dec_col, mag_col):
    if len({ra_col, dec_col, mag_col}) != 3:
        raise ValueError("Scegli tre colonne differenti.")
    output = []
    for row in rows:
        try:
            ra = float(row[ra_col]); dec = float(row[dec_col]); mag = float(row[mag_col])
        except (ValueError, TypeError, KeyError):
            continue
        if not all(map(math.isfinite, (ra, dec, mag))) or not (0 <= ra <= 360 and -90 <= dec <= 90):
            continue
        star = dict(row)
        star.update(ra=ra % 360, dec=dec, mag=mag)
        output.append(star)
    return output


def filter_catalog(stars, ra_min=0, ra_max=360, dec_min=-90, dec_max=90, mag_max=6):
    if not (0 <= ra_min <= 360 and 0 <= ra_max <= 360):
        raise ValueError("Ascensione retta fuori intervallo.")
    if not (-90 <= dec_min <= dec_max <= 90):
        raise ValueError("Intervallo di declinazione non valido.")
    if ra_min <= ra_max:
        ra_match = lambda ra: ra_min <= ra <= ra_max
    else:
        ra_match = lambda ra: ra >= ra_min or ra <= ra_max
    return [s for s in stars if ra_match(s["ra"]) and dec_min <= s["dec"] <= dec_max and s["mag"] <= mag_max]


def export_csv(path, stars):
    if not stars:
        raise ValueError("Nessuna stella da esportare.")
    columns = list(stars[0])
    with open(path, "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader(); writer.writerows(stars)
