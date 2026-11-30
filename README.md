# Stellar Sonification Lab — 1.7.9

A Python desktop application for exploring astronomical data through visualization and sound. Developed for the Software and Computing course at the University of Bologna.

The project connects astronomy, music and science education. Users can explore stellar catalogues and change the mathematical relations between astronomical properties and musical parameters.

## Main features

- Basic and Advanced operating modes.
- CSV, TSV and optional FITS, VOTable, ECSV and named-column ASCII import.
- Astronomical filters for right ascension, declination, magnitude and colour index.
- Interactive 2D stellar map and rotatable celestial sphere with orthographic projection.
- Configurable time, pitch and velocity mappings.
- Nebula Ambient sound synthesis with waveform and WAV caching.
- Playback, seeking, loop region and audiovisual synchronization.
- WAV, MIDI and filtered CSV export.
- Project storage in JSON-based `.sslproj` files.

## Installation and launch

Python 3.10 or later is required, with Tkinter available. From the project directory, install the dependencies and launch the application:

```bash
python3 -m pip install .
python3 app.py
```

For additional astronomical catalogue formats, install the optional Astropy dependency:

```bash
python3 -m pip install '.[astronomy]'
```

On macOS, you can also double-click `Launch Stellar Lab.command` after installing the dependencies. If macOS blocks the launcher, use Control-click → Open. Audio playback currently uses the macOS `afplay` command.

## Quick start

1. Open File → Load Astronomical Catalog and select `data/example_catalog.csv` or another supported catalogue.
2. Select the appropriate columns for RA, Dec, magnitude and optional B−V. Coordinates without unit information are assumed to be in degrees. Recognised angular units in Astropy tables are converted into degrees.
3. Use Basic mode for the main controls or Advanced mode for additional filters, visualization options and mappings.
4. Confirm numerical parameters with Return or by leaving the input field. Selection menus apply changes automatically. Use Reset to defaults to restore settings without unloading the catalogue.
5. Press Play to listen. Use the timeline, Play/Pause, Restart and loop controls to explore the sonification.
6. Export WAV or MIDI for the complete sonification or the selected loop region. Save a project to retain the catalogue and project settings.

## Sonification

The default mappings are:

| Astronomical parameter | Musical parameter |
| --- | --- |
| Right ascension | Note onset |
| B−V colour index | MIDI pitch |
| Apparent magnitude | MIDI velocity |

Advanced mode provides alternative mappings, fixed pitch or velocity and evenly spaced events. Missing B−V values produce MIDI note 60 (C4) under the default pitch mapping.

The audio engine uses NumPy and a single synthesized timbre, Nebula Ambient. WAV export uses mono 22,050 Hz, 16-bit PCM audio. MIDI export uses a standard format 0 file with 480 ticks per quarter note and a default tempo of 120 BPM. MIDI files can be opened in external music production software.

## Project structure

| Path | Purpose |
| --- | --- |
| `app.py` | Graphical interface and application coordination |
| `stellar_lab/` | Catalogue processing, visualization, mappings, audio, timeline and project modules |
| `tests/` | Automated unit and regression tests |
| `data/` | Example catalogue |
| `docs/` | Technical report and coverage results |
| `benchmarks/` | Performance measurement script and results |
| `pyproject.toml` | Package metadata and dependencies |

## Tests and code coverage

Run the automated tests from the project directory:

```bash
python3 -m unittest discover -s tests -v
```

Version 1.7.9 contains 80 tests in 17 test files. All 80 tests passed on the development iMac with Python 3.11.1 in 0.864 seconds. A NumPy binary compatibility warning appeared during catalogue-format tests and requires further investigation.

To measure statement coverage:

```bash
python3 -m pip install coverage
python3 -m coverage run --source=stellar_lab,app -m unittest discover -s tests
python3 -m coverage report -m
```

The measured coverage was approximately 90.3% for the `stellar_lab` package, 13% for `app.py` and 33% for the complete measured codebase. Many graphical interactions were tested manually. See [coverage results](docs/coverage_results.txt).

## Performance benchmark

The benchmark uses a real stellar CSV catalogue, shuffled with a fixed random seed. It measures catalogue import and preparation, filtering, mapping, WAV generation and MIDI export. Each measurement is repeated five times and the median is reported. The sonification duration is 60 seconds.

Run from the project directory with a suitable CSV containing RA, Dec, Vmag and B−V columns:

```bash
python3 benchmarks/benchmark_stellar.py /path/to/catalogue.csv
```

The script writes `benchmark_results.csv` in the current directory. The recorded results are available in [benchmark results](benchmarks/benchmark_results.csv).

| Stars | Import (ms) | Filter (ms) | Mapping (ms) | WAV (ms) | MIDI (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 199 | 1.406 | 0.095 | 0.647 | 327.910 | 1.603 |
| 1,000 | 5.419 | 0.475 | 3.377 | 356.848 | 6.641 |
| 5,000 | 28.408 | 2.362 | 17.708 | 563.301 | 41.272 |
| 9,096 | 49.463 | 4.251 | 35.002 | 793.960 | 76.183 |

These results describe the measured computational operations on the development iMac. Graphical responsiveness and memory usage require separate measurements. Results depend on the catalogue and hardware.

## Limitations

The stellar colour palette is illustrative. Catalogue coordinate frames, photometric bands and units require further validation. The celestial sphere represents stellar directions on a unit sphere; Earth has an illustrative size and fixed J2000 orientation. Sphere viewing mode and orientation are not saved in projects. Headerless fixed-width catalogues, sexagesimal coordinates and FITS images are not automatically supported. Audio playback depends on macOS, and visual synchronization is approximate. Further automated GUI tests and compatibility testing are planned.

## Documentation

- [Technical report (Markdown)](docs/technical-report.md)
- [Technical report (PDF)](docs/technical-report.pdf)
- [Version history](CHANGELOG.md)

The technical report describes the scientific background, mathematical mappings, software architecture, tests, educational goals, limitations and use of artificial intelligence during development.

## Credits

Earth texture: NASA Earth Observatory, [Blue Marble Next Generation](https://visibleearth.nasa.gov/collection/1484/blue-marble), distributed with Basemap data.
