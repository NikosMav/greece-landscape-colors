# Does Greek Lizard share the colors of Greece?

[![Tests](https://github.com/NikosMav/greece-landscape-colors/actions/workflows/tests.yml/badge.svg)](https://github.com/NikosMav/greece-landscape-colors/actions/workflows/tests.yml) [![Explorer](https://img.shields.io/badge/explorer-live-27766d)](https://nikosmav.github.io/greece-landscape-colors/) [![License: MIT](https://img.shields.io/badge/license-MIT-4a4943)](LICENSE)

A week on Lesvos prompted a question about a familiar uniform. How closely do its greens and brown resemble the landscapes of Greece? This study samples 356 locations across Greece with Sentinel-2 in spring and summer of 2025 and 2026. It converts each observation to a daylight color and compares the results with the numerical targets in the Greek Army's woodland fabric specification.

**[Open the interactive explorer](https://nikosmav.github.io/greece-landscape-colors/)** · [Ελληνική περίληψη](docs/summary-el.md) · [Sources and photo credits](docs/sources.md)

![Modeled daylight color of every sampled site in spring and summer, plotted over a map of Greece](results/palette-match/colors_of_greece.png)

## Findings

1. **Individual landscapes rarely match a fabric shade.** Weighted by land area, the typical site-season lies **9.2 ΔE00** from the nearest of the three prescribed shades (95% interval 8.9–9.5). Only **6%** of the land is within ΔE00 5, an easily visible difference. Just one of 1,340 observations falls within the specification's own production tolerance. [Palette analysis](results/palette-match/README.md)
2. **Greece is more olive and yellow than the fabric.** Three colors chosen from the observations reach **4.7 ΔE00**. The single pooled national mean color reaches **8.0**, closer than all three fabric shades together. The fabric's deep green is darker, greener and less yellow than almost all of the sampled ground.
3. **In near-infrared the fabric does fit.** Sentinel-2 B08 reflectance of **71%** of the land lies inside the specification's 780–1000 nm limits. Only **3%** of the land matches in both visible color and NIR. [Near-infrared analysis](results/nir/README.md)
4. **Summer brightens Greece, and did so by less in 2026.** At 335 matched sites, red reflectance rose 2.51 percentage points from spring to summer in 2025 and 1.63 in 2026. The smaller 2026 rise holds under every timing and tie-breaking check. [Two-year comparison](results/2025-2026/README.md) · [Sensitivity](results/2025-2026/sensitivity.md)

![Fabric, optimal and mean palettes, cumulative color differences and landscape colors in the a*–b* plane](results/palette-match/palette_match.png)

The numbers describe surface color seen from orbit. They say nothing about how well the uniform conceals a person. Pattern, shade proportions, viewing distance and texture are outside the calculation. [Limits of the palette comparison](results/palette-match/README.md#limits)

## How it works

```mermaid
flowchart LR
    A[GISCO outline of Greece] --> B[Equal-area 30 km grid<br/>one weighted point per cell]
    B --> C[Earth Search STAC<br/>Sentinel-2 L2A, 4 bins per season]
    C --> D[SCL cloud screen<br/>10 m RGB, B08 at each point]
    B --> E[ESA WorldCover 2021 label]
    D --> F[Paired spring/summer triplets<br/>2025 and 2026, same sites]
    F --> G[Band-to-XYZ conversion<br/>benchmarked on reference spectra]
    G --> H[CIELAB + ΔE00 vs fabric targets<br/>weighted k-medoids palette]
    F --> I[Seasonal change<br/>spatial block bootstrap]
    D --> J[NIR vs fabric limits]
```

| Step | Script | Output |
| --- | --- | --- |
| Sample sites, search and read Sentinel-2 | [`atlas.py`](atlas.py), [`sources.py`](sources.py) | [`results/2025`](results/2025/), [`results/2026`](results/2026/) |
| Compare years at the same sites | [`compare_years.py`](compare_years.py), [`seasonal_sensitivity.py`](seasonal_sensitivity.py) | [`results/2025-2026`](results/2025-2026/) |
| Benchmark the color conversion on reference spectra | [`validate_visible_color.py`](validate_visible_color.py), [`compare_visible_color.py`](compare_visible_color.py) | [`results/visible-color`](results/visible-color/) |
| Score every observation against the fabric | [`palette_match.py`](palette_match.py), [`landscape_lightness.py`](landscape_lightness.py) | [`results/palette-match`](results/palette-match/) |
| Read and compare near-infrared | [`fetch_nir.py`](fetch_nir.py), [`nir_match.py`](nir_match.py) | [`results/nir`](results/nir/) |
| Interactive explorer | [`site/`](site/) | [GitHub Pages](https://nikosmav.github.io/greece-landscape-colors/) |

The analysis results can be recomputed offline from the bundled Parquet samples. CI runs this on Python 3.11–3.13: it rebuilds the two-year comparison, the national color, the palette scores and the near-infrared summary, then checks them against the published files. Sampling Sentinel-2 again and rerunning the spectral benchmarks need network access to the original sources.

[![Terra satellite view of tan valleys, dark green mountains and the islands of the Aegean](docs/images/greece-terra-modis.jpg)](https://science.nasa.gov/earth/earth-observatory/greece-4778/)

*Greece from Terra on 19 August 2004. True-color MODIS image by Jeff Schmaltz, NASA GSFC. This crop shows the landscape that motivated the question. The measurements come from Sentinel-2 in 2025–2026.* [Full NASA image](https://science.nasa.gov/earth/earth-observatory/greece-4778/)

## What changed between spring and summer?

Across **335 locations** with usable observations in all four windows, average red-band reflectance rose by **2.51 percentage points in 2025** and **1.63 in 2026**. Restricting observations to comparable parts of each season left 320 locations and gave increases of **2.56** and **1.69** points. A red-band increase means the land reflected more light in that wavelength band. Its visible hue also depends on the other bands. [Two-year estimates and uncertainty](results/2025-2026/README.md) · [Timing checks](results/2025-2026/sensitivity.md)

![Map of 2025 sampling locations across mainland Greece and the islands, alongside seasonal reflectance changes by land-cover class](results/2025/greece_seasonal_colors.png)

The grid contains 356 locations. The 335 retained across both years represent **96.8% of the grid’s land-area weight**. Each observation measures a 10 m pixel. The map shows how the sample is distributed and why an individual island or valley can have little evidence of its own. [2025 map and results](results/2025/run-results.md) · [2026 map](results/2026/greece_seasonal_colors.png) · [Seasonal distributions](results/2025/seasonal_distributions.png)

## Which Greece goes into the average?

The estimate weights each site by its grid cell’s land area and gives equal weight to April–May and July–August in each year. Removing built-up pixels has a small effect. Restricting the estimate to natural and semi-natural land cover also removes cropland and shifts it further.

| Landscape sample | Sites | Mean red reflectance | Mean green | Mean blue |
| --- | ---: | ---: | ---: | ---: |
| All paired sites | 335 | 8.72% | 8.49% | 5.40% |
| Excluding built-up pixels | 324 | 8.44% | 8.27% | 5.18% |
| Natural and semi-natural cover | 300 | 7.85% | 7.91% | 4.90% |

These percentages describe reflected light. The all-site estimate converts to daylight CIELAB **L* 33.40, a* −0.76, b* +16.29**. A 10 m pixel can contain soil, leaves and shadows. Averaging over the country also removes the information needed to tell how often each surface color occurs. [Land-cover definitions and color conversion](results/visible-color/national-mean.md#which-landscapes-are-represented)

The middle 80% of the weighted site-season estimates spans **22.63–42.82 in L***, with a median of **30.62**. Thirty triplets produced a nonphysical color coordinate. Removing them shifted the lightness of the pooled estimate from **33.40 to 33.55**. [Distribution, conversion check and reproducible figure](results/visible-color/lightness.md)

## How reliable is the color estimate?

<a href="https://commons.wikimedia.org/wiki/File:71st_Airmobile_Brigade.jpg"><img src="https://upload.wikimedia.org/wikipedia/commons/c/c1/71st_Airmobile_Brigade.jpg" alt="Greek uniforms in a 2007 photograph of the 71st Airmobile Brigade" width="420"></a>

*Hellenic Army uniforms in 2007, before the 2023 announcement. Photo by Marcinberet, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).*

The Greek Army publishes three daylight color targets for woodland rip-stop No. 225. This gives the comparison a traceable textile reference. Print runs, wear and the later uniform announced in 2023 each raise separate questions about which garment a photograph represents. [Uniform history and primary sources](docs/sources.md#the-uniform)

On the satellite side, the project tested the conversion on **928 Greek soil samples**. For simulated Sentinel-2A bands, the published Sovdat conversion gave a median color difference of **0.76 ΔE00** and a 90th percentile of **2.32** against laboratory spectra. Smaller values mean closer agreement. These errors apply to air-dried soil under the benchmark conditions. Establishing accuracy for a Greek landscape pixel would also require an independent measurement on the ground around the time of the overpass. [Greek soil benchmark](results/visible-color/soil-transfer.md) · [Outdoor-scene benchmark](results/visible-color/README.md)

## Reproduce

With Python 3.11 or newer, from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -r requirements-color.txt
python -m unittest discover -v         # includes offline checks of the published numbers
python compare_years.py results/2025 results/2026 runs/2025-2026
python palette_match.py --output runs/palette-match
python nir_match.py --output runs/nir
```

These commands use the published samples and run offline once the dependencies are installed. Resampling Sentinel-2 from scratch reads about 10.7 GB of remote raster blocks per year. [Full reproduction guide](docs/reproduce.md) · [Sampling and uncertainty](docs/methods.md) · [2025 observations, paired sites and scene manifest](results/2025/) · [2026 data](results/2026/)

Contains modified Copernicus Sentinel data 2025–2026. © EuroGeographics for the administrative boundaries. © ESA WorldCover project 2021. [Data terms](docs/methods.md#data-sources) · Code under the [MIT License](LICENSE) · [How to cite](CITATION.cff)
