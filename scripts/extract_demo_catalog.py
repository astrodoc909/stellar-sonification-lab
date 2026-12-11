"""Extract the demo catalog from HYG v4.1 (standard library only)."""
import argparse
import csv
import math


def extract(source, destination):
    with open(source, encoding='utf-8-sig', newline='') as stream:
        candidates = []
        for row in csv.DictReader(stream):
            if not row['hip']:
                continue
            try:
                ra, dec, mag, bv = (float(row[k]) for k in ('ra', 'dec', 'mag', 'ci'))
            except (ValueError, TypeError):
                continue
            if not all(map(math.isfinite, (ra, dec, mag, bv))):
                continue
            candidates.append((mag, row['hip'], row['proper'], ra * 15, dec, bv))
    selected = {}
    for mag, hip, name, ra, dec, bv in sorted(candidates, key=lambda r: r[0]):
        if hip not in selected:
            selected[hip] = (name or f'HIP {hip}', ra, dec, mag, bv, hip)
        if len(selected) == 199:
            break
    with open(destination, 'w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['name', 'ra', 'dec', 'mag', 'bv', 'hip'])
        for name, ra, dec, mag, bv, hip in sorted(selected.values(), key=lambda r: r[1]):
            writer.writerow([name, *(f'{v:.8f}' for v in (ra, dec, mag, bv)), hip])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('destination')
    args = parser.parse_args()
    extract(args.source, args.destination)
