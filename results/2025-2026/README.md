# Did summer change Greece the same way in 2025 and 2026?

> **In short:** in both years the land reflected more red light in summer than in spring. The rise was smaller in 2026 (1.6 points) than in 2025 (2.5 points), measured at the same 335 places. Cropland changed most between the years. [Glossary](../../docs/glossary.md)

The two runs sampled the same 356 locations in Greece. The primary comparison uses the subset with at least two usable Sentinel-2 dates in each April–May and July–August window in both years.

| Coverage | Locations | Share of total sample weight |
| --- | ---: | ---: |
| 2025 considered separately | 337 | 97.7% |
| 2026 considered separately | 340 | 98.8% |
| Both years, two dates per window | 335 | 96.8% |
| Both years, three dates per window | 294 | 82.5% |

![Year-to-year comparison of red-band seasonal reflectance changes](red_band_comparison.png)

## Seasonal changes in the national sample

All values are area-weighted means in reflectance percentage points. The annual estimates use summer minus spring at each site. The contrast subtracts the 2025 shift from the 2026 shift at the same site, and its exploratory 95% interval resamples spatial blocks.

| Band | 2025 shift | 2026 shift | Between-year contrast | 95% interval |
| --- | ---: | ---: | ---: | --- |
| Red | +2.51 | +1.63 | -0.89 | [-1.71, -0.17] |
| Green | +0.75 | +0.38 | -0.37 | [-1.05, +0.20] |
| Blue | +0.79 | +0.36 | -0.43 | [-0.94, +0.05] |

## Red-band changes by land-cover class

| Reference land cover | Shared sites | 2025 shift | 2026 shift | Between-year contrast | 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| Tree cover | 147 | +0.67 | +0.82 | +0.15 | [-0.37, +0.62] |
| Grassland | 102 | +5.09 | +3.86 | -1.23 | [-3.55, +0.25] |
| Shrubland | 44 | +3.11 | +2.53 | -0.58 | [-1.37, +0.22] |
| Cropland | 22 | +5.42 | +0.14 | -5.28 | [-10.24, -1.52] |
| Built-up | 11 | -0.85 | +0.79 | +1.64 | [+0.72, +2.06] |

[Sensitivity to acquisition timing, seasonal summary, water labels and spatial block size](sensitivity.md)

## Reading the comparison

Grassland and shrubland showed higher red-band reflectance in summer in both years. The grassland difference between years shrank from −1.23 to −0.25 percentage points when the minimum rose from two to three dates, showing that its apparent year-to-year weakening depends on the sample. Cropland showed the largest difference among the four most-sampled classes, and the result was similar in the stricter subset of 21 cropland sites. The national red-band shift was smaller in 2026 under both requirements.

The estimates describe the shared clear-sky sample over two years. Cloud screening, the dates selected within each window, illumination, land use, and the mix of Sentinel-2 satellites can influence the measured shifts. The product processing baseline also changed between years.

[All bands and the three-date sensitivity check](summary.json) · [2026 seasonal distributions](../2026/seasonal_distributions.png) · [Methods and limitations](../../docs/methods.md#comparing-years-at-the-same-sites)

Contains modified Copernicus Sentinel data 2025–2026. © ESA WorldCover project 2021.
