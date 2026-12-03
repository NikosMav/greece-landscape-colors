# Greece in Two Seasons

**How closely do the colors of Greek Lizard camouflage resemble the colors of Greece’s landscapes?** The first step is to measure how those landscapes change across seasons. This project uses Sentinel-2 imagery to compare visible-band surface reflectance at the same locations across Greece.

## Phase 1 · Greece’s seasonal landscape reflectance

![Map of paired sampling coverage across Greece and a chart of seasonal reflectance changes by land cover](results/2025/greece_seasonal_colors.png)

### What the first run found

From April–May to July–August 2025, mean red-band reflectance increased by **5.0 percentage points in grassland** and **3.1 in shrubland**. Both estimates were similar when the analysis required three clear dates per season. The shift was smaller in tree cover. The cropland estimate had a wider uncertainty interval.

| 2025 run | Result |
| --- | ---: |
| Sampling locations | 356 |
| Locations with usable observations in both seasons | 337 |
| Area-weighted paired coverage | 97.7% |
| Sentinel-2 scenes read | 579 |

The project estimates seasonal differences in clear observations. The 10 m pixels mix vegetation, soil, and other surfaces. View geometry, seasonal land use, and the cloud mask can influence the result.

[Seasonal reflectance distributions](results/2025/seasonal_distributions.png) show the spread and overlap behind the averages for the national sample and the four most-sampled land-cover classes. Each curve uses the same paired locations in both seasons and weights them by sampled land area. Each band is shown separately.

[Full results and sensitivity check](results/2025/run-results.md) · [Sampling, sources, and limitations](docs/methods.md)

### Did the seasonal shift recur in 2026?

The comparison retained **335 of 356 locations**, accounting for **96.8% of the total grid-cell area weight**. Mean red-band reflectance rose from spring to summer in both years. Grassland and shrubland showed increases in both years, while cropland rose by **5.42 percentage points in 2025** and **0.14 in 2026** across 22 shared sites.

[Read the two-year results and uncertainty intervals](results/2025-2026/README.md) · [View the 2026 coverage map](results/2026/greece_seasonal_colors.png)

The national summer increase in red-band reflectance persisted when both years used the same parts of each season. Individual islands and rare land-cover classes have much less evidence. [Sampling and timing checks](results/2025-2026/sensitivity.md)

## Phase 2 · Greek Lizard color comparison

The [first color benchmark](results/visible-color/README.md) tested how accurately Sentinel‑2’s three visible bands can recover CIE daylight colors from outdoor reference spectra. A fitted conversion reduced median error to about **2.9 ΔE00**, with larger errors on some held-out locations. This quantifies one source of uncertainty ahead of a textile comparison.

The [Greek soil benchmark](results/visible-color/soil-transfer.md) compares that model with a published Sentinel‑2 color conversion on **928 independent lab spectra from Greece**. With all three conversions normalized to the same neutral white, the adapted Sovdat conversion had the lowest median (**0.76 ΔE00**) and 90th-percentile error (**2.32 ΔE00**) on simulated Sentinel‑2A soil measurements. The 90th-percentile ranking changed when the Portugal fit was unconstrained.

The [national mean and textile comparison](results/visible-color/national-mean.md) uses the published woodland rip-stop No. 225 specification. The estimated landscape mean falls within the three prescribed colors’ ranges on each Lab axis separately. This result describes one average across 335 sites and two seasonal windows in each of two years. Actual garments and field colors still need independent measurement.

## Reproduce the analysis

Use Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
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

## Explore the published data

The files below describe the first run. Equivalent files are available for the [2026 run](results/2026/).

| File | Contents |
| --- | --- |
| [Paired sites](results/2025/paired_sites.parquet) | Sample weights, land-cover labels, and seasonal reflectance at each site |
| [Observations](results/2025/observations.parquet) | Source scene, date, quality class, and band values for each sampled observation |
| [Scene manifest](results/2025/scene_manifest.json) | Selected scenes, raster links, calibration metadata, and checksums |
| [Summary](results/2025/summary.json) | Coverage, class estimates, intervals, and the three-date sensitivity check |

Contains modified Copernicus Sentinel data 2025–2026. © EuroGeographics for the administrative boundaries. © ESA WorldCover project 2021. See the [data sources and terms](docs/methods.md#data-sources) for details.
