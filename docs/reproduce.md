# Reproduce the landscape analysis

Run these commands from the repository root with Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-color.txt
python -m unittest discover -v
```

Regenerate the figure and statistics from the published sample. This reads the bundled Parquet data and retrieves the boundary outline.

```bash
mkdir -p runs/replot-2025
cp -R results/2025/. runs/replot-2025/
python atlas.py --report-only --output runs/replot-2025
python plot_distributions.py runs/replot-2025
```

The distribution figure can also be regenerated directly from the bundled Parquet and summary files without downloading imagery or boundaries.

Rebuild the two-year comparison from both published samples without downloading imagery.

```bash
python compare_years.py results/2025 results/2026 runs/2025-2026
```

To sample Sentinel-2 again from scratch, use the original sampling settings.

```bash
python atlas.py --year 2025 --block-km 30 --sites-per-block 1 --seed 47 --output runs/2025
python atlas.py --year 2026 --sites-from results/2025 --output runs/2026
```

A full run reads remote raster blocks. The first run used about 10.7 GB of raster response payloads. Add `--benchmark-blocks 8` and choose a separate output folder for a quick connectivity check.

Score every observation against the fabric targets and compare near-infrared reflectance with the fabric limits. Both commands run offline from the bundled data.

```bash
python -m pip install -r requirements-color.txt
python palette_match.py --output runs/palette-match
python nir_match.py --output runs/nir
```

To re-read Sentinel-2 B08 for the same observations, run `python fetch_nir.py results/2025 results/2026 --output runs/nir`. This needs network access and reads one pixel from each of 648 scenes.

For the color conversion experiments, see the [outdoor benchmark](../results/visible-color/README.md#reproduce) and the [Greek soil benchmark](../results/visible-color/soil-transfer.md#reproduce).
