"""Deterministic synthetic workload; not an observational catalogue."""
import csv
import random
import tempfile
from pathlib import Path
from benchmark_stellar import measure, median, load_catalog, prepare_catalog, identify_columns, filter_catalog, filter_by_color, events_for_stars, render_wav, write_midi, TIMBRES
import math
import platform
import numpy
import matplotlib


def main():
    rng = random.Random(42)
    rows = [(f'Synthetic {i}', rng.uniform(0,360), math.degrees(math.asin(rng.uniform(-1,1))), rng.uniform(0,8), rng.uniform(-0.3,1.8)) for i in range(10000)]
    fields = ['name','ra','dec','mag','bv']
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for n in (199,1000,5000,10000):
            source = folder/'sample.csv'
            with source.open('w',newline='') as f:
                writer = csv.writer(f); writer.writerow(fields); writer.writerows(rows[:n])
            mapping = identify_columns(fields)
            timings = []
            for _ in range(5):
                stars,a = measure(lambda: prepare_catalog(load_catalog(source)[1],mapping['ra'],mapping['dec'],mapping['mag']))
                selected,b = measure(lambda: filter_by_color(filter_catalog(stars,mag_max=float('inf')),mapping['bv']))
                events,c = measure(lambda: events_for_stars(selected,60,mapping['bv']))
                _,d = measure(lambda: render_wav(folder/'audio.wav',events,60,TIMBRES[0]))
                _,e = measure(lambda: write_midi(folder/'audio.mid',selected,60,mapping['bv']))
                assert len(selected)==len(events)==n
                timings.append((a,b,c,d,e))
            result = [n]+[round(median(v),3) for v in zip(*timings)]
            results.append(result); print(result,flush=True)
    with Path(__file__).with_name('scaling_results.csv').open('w',newline='') as f:
        writer=csv.writer(f); writer.writerow(['stars','import_ms','filter_ms','mapping_ms','wav_ms','midi_ms']); writer.writerows(results)
    print(platform.platform(),platform.python_version(),numpy.__version__,matplotlib.__version__)

if __name__=='__main__':
    main()
