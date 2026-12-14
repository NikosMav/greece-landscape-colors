# First national run, 2025

> **In short:** the 2025 run sampled 356 places and read 579 satellite images in about 15 minutes. 337 places had at least two clear images in both spring and summer. Grassland and cropland brightened most in summer; tree cover barely changed. [Glossary](../../docs/glossary.md)

April–May and July–August 2025, Sentinel-2 Collection 1 surface reflectance.

- The sample spans 356 30 km blocks and 356 sites across the national GISCO frame. One site was drawn in each block.
- At least two usable dates in each season were available at 337 sites, representing 97.7% of the area-weighted sample. At least three dates were available at 306 sites, representing 86.0%.
- The run selected 579 scenes. 0 scene reads failed. The packaged records include 2,848 site–scene observations before quality filtering.
- The timed run took 14.8 minutes with a cached catalog and 24 workers. Logged raster range response headers accounted for 10.71 GB of payload. This excludes catalog traffic and HTTP headers.

## Paired changes

Values are weighted mean changes in reflectance percentage points. The three-date column uses the subset with at least three valid observations in each season.

| Reference land cover | Sites paired at two dates | Red | Green | Blue | Red at three dates |
|---|---:|---:|---:|---:|---:|
| Bare or sparse | 6 | +4.77 | +4.68 | +3.99 | +4.77 |
| Built-up | 11 | -0.85 | +0.29 | -0.43 | -0.03 |
| Cropland | 22 | +5.42 | +2.68 | +2.16 | +5.65 |
| Grassland | 103 | +4.96 | +1.80 | +1.79 | +5.20 |
| Shrubland | 44 | +3.11 | +1.58 | +1.43 | +3.25 |
| Tree cover | 148 | +0.64 | -0.36 | -0.10 | +0.79 |

The estimates describe the clear observations in this sampling design and one year. Geometry, seasonal land use, atmospheric residuals and the strict scene mask all contribute to the measured signal. Treat the figure's intervals as exploratory and conditional on the observed paired sites.

© EuroGeographics for the administrative boundaries. Contains modified Copernicus Sentinel data 2025. © ESA WorldCover project 2021.
