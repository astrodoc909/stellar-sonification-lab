# Example astronomical catalog

`example_catalog.csv` contains 199 stars selected from the HYG Database v4.1 by David Nash (Astronexus).

Source: https://github.com/astronexus/HYG-Database/tree/main/hyg

Original file: https://raw.githubusercontent.com/astronexus/HYG-Database/main/hyg/CURRENT/hygdata_v41.csv

The selection uses the lowest apparent V magnitudes among records with a HIP identifier and finite RA, Dec, magnitude and color index. Duplicate HIP identifiers are removed, keeping the brightest record. The selected stars are sorted by increasing RA. RA is converted from hours to degrees; unnamed stars are labeled with their HIP identifier. Numeric values are formatted to eight decimal places, which does not imply measurement precision.

| Column | Meaning |
|---|---|
| name | Proper name or HIP label |
| ra | Right ascension (degrees, HYG J2000 coordinates) |
| dec | Declination (degrees, HYG J2000 coordinates) |
| mag | Apparent visual magnitude |
| bv | B−V color index (magnitudes) |
| hip | Hipparcos identifier |

To reproduce the selection, download the original CSV and run from the project root:

```sh
python3 scripts/extract_demo_catalog.py /path/to/hygdata_v41.csv data/example_catalog.csv
```

## Attribution and license

Derived from the HYG Database v4.1, David Nash / Astronexus, under its declared Creative Commons Attribution-ShareAlike 4.0 International license: https://creativecommons.org/licenses/by-sa/4.0/.

Changes: selection of 199 records, column selection and renaming, RA unit conversion, fallback labels, sorting and numeric formatting. The derived CSV is distributed under CC BY-SA 4.0; see `LICENSE-CC-BY-SA-4.0.txt`. The independent application code is MIT licensed. HYG incorporates earlier astronomical catalogs; their underlying rights have not been independently audited. See the upstream documentation for source credits and provenance.
