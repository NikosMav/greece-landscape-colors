# Does Greek Lizard share the colors of Greece?

A week on Lesvos prompted a question about a familiar uniform. How closely do its greens and brown resemble the landscapes of Greece? This study follows the same Sentinel-2 sampling locations from spring into summer in 2025 and 2026, then compares their national average with a published Greek woodland fabric standard.

[Ελληνική περίληψη](docs/summary-el.md) · [National color comparison](results/visible-color/national-mean.md) · [Sources and photo credits](docs/sources.md)

[![Terra satellite view of tan valleys, dark green mountains and the islands of the Aegean](docs/images/greece-terra-modis.jpg)](https://science.nasa.gov/earth/earth-observatory/greece-4778/)

*Greece from Terra on 19 August 2004. True-color MODIS image by Jeff Schmaltz, NASA GSFC. This crop shows the landscape that motivated the question. The measurements below come from Sentinel-2 in 2025–2026.* [Full NASA image](https://science.nasa.gov/earth/earth-observatory/greece-4778/)

**The answer at national scale is limited.** The estimated landscape average falls between the lightest and darkest of the three fabric targets. It also falls between their extremes on each of the two color axes. A single average can pass all three checks even if few individual landscapes resemble a printed shade. The study therefore leaves the frequency of a match and the uniform’s effectiveness unresolved. All numerical comparisons use satellite observations and the fabric specification. [Calculation and assumptions](results/visible-color/national-mean.md)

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

## Reproduce the main result

With Python 3.11 or newer, run the two-year comparison from the repository root. The command uses the published samples and works offline once the dependencies are installed.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python compare_years.py results/2025 results/2026 runs/2025-2026
```

[Full reproduction guide](docs/reproduce.md) · [Sampling and uncertainty](docs/methods.md) · [2025 observations, paired sites and scene manifest](results/2025/) · [2026 data](results/2026/)

Contains modified Copernicus Sentinel data 2025–2026. © EuroGeographics for the administrative boundaries. © ESA WorldCover project 2021. [Data terms](docs/methods.md#data-sources)
