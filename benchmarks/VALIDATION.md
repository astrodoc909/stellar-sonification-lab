# Scientific and technical audit — v1.8.46

Executed on Linux x86_64, Python 3.13.5, NumPy 2.3.5, Matplotlib 3.10.8. NumPy is outside the declared range (<2); these results are preliminary with respect to supported dependencies. No macOS audio latency measurement was performed.

Commands from project root:

- `xvfb-run -a python -m pytest -q -rs --cov=stellar_lab --cov=app --cov-report=term`
- `python benchmarks/benchmark_stellar.py data/example_catalog.csv`
- `python benchmarks/benchmark_scaling.py`

118 passed, 2 skipped (optional Astropy unavailable), 11 subtests passed. Statement coverage 66% (2134 statements, 716 missed). See docs/coverage_results.txt.

Benchmark CSVs contain fresh medians of five runs for 60-second scans. The real catalogue contains 199 stars; synthetic workloads use seed 42. Timings are environment-specific.

Two repeated default WAV and MIDI exports from the original catalogue produced identical SHA-256 hashes within this environment:

- WAV: 4f76003ff591d9459fa58b880493ec98d1b1dfeda824f89cf54ac1ce4f0ce0fd
- MIDI: a2f941e81748f71c5c6a3c04e16b62930673772aa67a69d46316939381a51b24

WAV: mono PCM16, 22050 Hz, 1362690 frames, 61.8 seconds. MIDI timing and loop export regression tests passed. Mapping is representational, not a physical conversion of stellar radiation into acoustic frequencies. Fixed J2000 Earth orientation is illustrative.

Application and engine unchanged. The approved v1.8.46 technical report is in docs/technical-report.pdf. macOS validation used Python 3.11.1, NumPy 1.26.4, Matplotlib 3.10.9 and Astropy 5.3.4: 120 tests passed in 2.409 seconds. The import warning remains unresolved. Clean installation on additional platforms and native audio latency remain outstanding. A repeat Linux unittest run under Xvfb passed 118 tests with two Astropy skips.
