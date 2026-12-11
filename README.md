# Stellar Sonification Lab — 1.8.46

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25086856.svg)](https://doi.org/10.5281/zenodo.25086856)

A Python desktop application for exploring astronomical data through visualization and sound. An independent software project by Giuseppe Bellomo, originally developed in the context of the Software and Computing course at the University of Bologna.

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
2. Select the appropriate columns for RA, Dec, magnitude and optional B−V. Coordinates without unit information are assumed to be in degrees. Recognised angular units in Astropy tables are converted into degrees. Explicit incompatible units in automatically identified coordinate columns are rejected. Unrecognised column names require manual selection. Gaia G and BP−RP cannot be selected as Johnson V and B−V; generic column names still require user verification.
3. Use Basic mode for the main controls or Advanced mode for additional filters, visualization options and mappings.
4. Confirm numerical parameters with Return or by leaving the input field. Selection menus apply changes automatically. In Advanced mode, use Reset to defaults to restore settings without unloading the catalogue.
5. Press Play to listen. Use the timeline, Play/Pause, Restart and loop controls to explore the sonification.
6. Export WAV or MIDI directly for the complete sonification when Loop is OFF. When Loop is ON, choose the complete sonification or the selected loop region. Save a project to retain the catalogue and project settings.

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

Version 1.8.46 passed all 120 tests on macOS (Python 3.11.1, NumPy 1.26.4, Matplotlib 3.10.9, Astropy 5.3.4) in 2.409 seconds. The Linux audit passed 118 tests with two optional Astropy tests skipped. A NumPy binary compatibility warning on macOS remains unresolved; Linux used NumPy 2.3.5, outside the declared dependency range.

To measure statement coverage:

```bash
python3 -m pip install coverage
python3 -m coverage run --source=stellar_lab,app -m unittest discover -s tests
python3 -m coverage report -m
```

The Linux audit measured 66% statement coverage (2,134 statements). See [coverage results](docs/coverage_results.txt) and [validation](benchmarks/VALIDATION.md).

## Performance benchmark

The benchmark measures catalogue import, filtering, mapping, WAV generation and MIDI export for a 60-second scan. Results are medians of five runs.

```bash
python3 benchmarks/benchmark_stellar.py data/example_catalog.csv
python3 benchmarks/benchmark_scaling.py
```

The scripts overwrite their respective CSV files in `benchmarks/`. Archive results separately for each environment.

| Operation (ms), 199 stars | Linux | macOS Intel |
| --- | ---: | ---: |
| Import | 0.573 | 1.063 |
| Filter | 0.039 | 0.103 |
| Mapping | 0.181 | 0.548 |
| WAV | 126.721 | 293.782 |
| MIDI | 0.715 | 1.535 |

Synthetic workloads extend to 10,000 stars. See the [technical report](docs/technical-report.pdf) and the CSV results in `benchmarks/`. These measurements do not establish playback latency or educational effectiveness.

## Limitations

The stellar colour palette is illustrative. Catalogue coordinate frames, photometric bands and units require further validation. The celestial sphere represents stellar directions on a unit sphere; Earth has an illustrative size and fixed J2000 orientation. Sphere viewing mode and orientation are not saved in projects. Headerless fixed-width catalogues, sexagesimal coordinates and FITS images are not automatically supported. Audio playback depends on macOS, and visual synchronization is approximate. Further automated GUI tests and compatibility testing are planned.

## Documentation

- [Historical report v1.7.9 (Markdown)](docs/history/technical-report-v1.7.9.md)
- [Technical report (PDF)](docs/technical-report.pdf)
- [Version history](CHANGELOG.md)

The current technical report describes the mathematical model, implementation, validation and limitations. The historical report documents earlier development and AI assistance.

## Credits

Earth texture: NASA Earth Observatory, [Blue Marble Next Generation](https://visibleearth.nasa.gov/collection/1484/blue-marble), distributed with Basemap data.

The current report, benchmark and coverage snapshots describe v1.8.46.

## Example catalog

The bundled example contains 199 real stars derived from HYG v4.1 (David Nash / Astronexus), under the declared CC BY-SA 4.0 license. See [catalog documentation](data/README.md) for attribution, selection criteria and reproduction instructions. The application code remains MIT licensed.

### Temporal resolution and event density

For N selected stars and a full sonification duration T (seconds), the nominal mean event density is N/T events/s and the mean time budget per event is T/N seconds (undefined for N = 0). These values refer to the full catalog selection, not the loop region, and do not represent actual consecutive onset intervals. With RA-based mappings, events can cluster or coincide; uniform mapping distributes onsets evenly. Increasing T stretches onset timing without changing mapped pitch or velocity. The transport provides restart, ±5-second seeking, play/pause and an explicit Loop ON/OFF state. Seeking is bounded by the active loop or full duration.

Interface feedback: silent blue hover outlines, except File, mode selectors and map view selectors.
