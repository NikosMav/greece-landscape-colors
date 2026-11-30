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

The project estimates seasonal differences in the clear observations of the 2025 sample. The 10 m pixels mix vegetation, soil, and other surfaces. View geometry, seasonal land use, and the cloud mask can influence the result. A second year will show which patterns recur.

[Seasonal reflectance distributions](results/2025/seasonal_distributions.png) show the spread and overlap behind the averages for the national sample and the four most-sampled land-cover classes. Each curve uses the same paired locations in both seasons and weights them by sampled land area. Each band is shown separately.

[Full results and sensitivity check](results/2025/run-results.md) · [Sampling, sources, and limitations](docs/methods.md)

## Phase 2 · Greek Lizard color comparison

The textile comparison is pending. It requires calibrated swatches from a documented garment and validation of the conversion from satellite reflectance to a shared color space. The comparison would describe visible color overlap at the landscape scale. Concealment effectiveness is outside the scope of the study.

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

To sample Sentinel-2 again from scratch, use the original sampling settings.

```bash
python atlas.py --year 2025 --block-km 30 --sites-per-block 1 --seed 47 --output runs/2025
```

A full run reads remote raster blocks. The first run used about 10.7 GB of raster response payloads. Add `--benchmark-blocks 8` and choose a separate output folder for a quick connectivity check.

## Explore the published data

| File | Contents |
| --- | --- |
| [Paired sites](results/2025/paired_sites.parquet) | Sample weights, land-cover labels, and seasonal reflectance at each site |
| [Observations](results/2025/observations.parquet) | Source scene, date, quality class, and band values for each sampled observation |
| [Scene manifest](results/2025/scene_manifest.json) | Selected scenes, raster links, calibration metadata, and checksums |
| [Summary](results/2025/summary.json) | Coverage, class estimates, intervals, and the three-date sensitivity check |

Contains modified Copernicus Sentinel data 2025. © EuroGeographics for the administrative boundaries. © ESA WorldCover project 2021. See the [data sources and terms](docs/methods.md#data-sources) for details.
