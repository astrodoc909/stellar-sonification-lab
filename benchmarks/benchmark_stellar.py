"""Benchmark Stellar Sonification Lab using a real CSV catalogue."""
import argparse
import csv
import random
import sys
import tempfile
from pathlib import Path
from statistics import median
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stellar_lab.catalog import load_catalog, prepare_catalog, filter_catalog, identify_columns, validate_photometry
from stellar_lab.color_filter import filter_by_color
from stellar_lab.playback import events_for_stars, render_wav, TIMBRES
from stellar_lab.sonification import write_midi
import numpy  # Exclude one-time library import from timings.


def measure(function):
    start = perf_counter()
    result = function()
    return result, (perf_counter() - start) * 1000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalogue', type=Path)
    args = parser.parse_args()
    columns, rows = load_catalog(args.catalogue)
    mapping = identify_columns(columns)
    if not all(mapping.values()):
        parser.error(f"Missing required astronomical columns: {mapping}")
    validate_photometry(mapping["mag"], mapping["bv"])
    if not rows:
        parser.error("Empty catalogue")
    random.Random(42).shuffle(rows)
    fields = ['stars', 'import_ms', 'filter_ms', 'mapping_ms', 'wav_ms', 'midi_ms']
    results = []
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        for size in sorted({min(n, len(rows)) for n in (199, 1000, 5000, len(rows))}):
            source = folder / 'sample.csv'
            with source.open('w', newline='', encoding='utf-8') as stream:
                writer = csv.DictWriter(stream, fieldnames=columns)
                writer.writeheader()
                writer.writerows(rows[:size])
            timings = []
            for _ in range(5):
                stars, a = measure(lambda: prepare_catalog(load_catalog(source)[1], mapping["ra"], mapping["dec"], mapping["mag"]))
                if not stars:
                    raise ValueError("No valid stars in sample")
                selected, b = measure(lambda: filter_by_color(filter_catalog(stars, mag_max=float('inf')), mapping["bv"]))
                events, c = measure(lambda: events_for_stars(selected, 60, mapping["bv"]))
                _, d = measure(lambda: render_wav(folder / 'audio.wav', events, 60, TIMBRES[0]))
                _, e = measure(lambda: write_midi(folder / 'audio.mid', selected, 60, mapping["bv"]))
                timings.append((a,b,c,d,e))
            result = [len(selected)] + [round(median(values), 3) for values in zip(*timings)]
            results.append(result)
            print(' | '.join(f'{key}: {value}' for key,value in zip(fields,result)), flush=True)
    output = Path(__file__).resolve().with_name('benchmark_results.csv')
    with output.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        writer.writerows(results)
    print('Saved benchmark_results.csv (milliseconds; median of five runs).')


if __name__ == '__main__':
    main()
