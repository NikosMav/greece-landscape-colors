# Methods and limitations

> **In short:** Greece is split into 30 km squares with one random point on land in each. For every point the study reads clear-sky Sentinel-2 pixels in spring and summer, keeps a typical reading per season, and weights each point by the land in its square. Uncertainty ranges come from repeating the analysis on resampled groups of neighboring squares. This page gives the exact settings and the known weak spots. [Glossary](glossary.md)

## Sampling design

| Decision | Implementation |
| --- | --- |
| Geographic frame | GISCO Greece 2024 at 1:1 million, including the mainland and mapped islands. Small islets can fall outside the generalized geometry. |
| Spatial sample | An equal-area EPSG:3035 grid with 30 km cells. For the 2025 run, draw one location uniformly over mapped land in each intersecting cell and weight it by the cell's mapped land area. |
| Seasonal windows | April–May and July–August in both years. Split each window into four time bins. For each site and bin, select the lowest-cloud catalog scene below 70% scene-level cloud cover that intersects the point. |
| Pixel screening | Keep Sentinel-2 L2A scene classes 4 and 5 and require valid values for all three visible bands. Read the visible bands at 10 m and the scene classification at 20 m using the nearest pixel in each source grid. Decode reflectance using the asset's scale and offset. |
| Seasonal statistic | Choose the observed RGB triplet nearest the component-wise seasonal median. Require two usable distinct dates in each window to report a paired site. |
| Land cover | Sample ESA WorldCover 2021 v200 at each location. Class labels describe the 2021 reference map. |
| Aggregation | Estimate weighted mean summer-minus-spring changes. Where at least ten larger blocks are available, calculate exploratory 95% intervals using 1,999 bootstrap resamples of adjacent 2 × 2 groups of grid blocks. |

The first run set a provisional 90% threshold for area-weighted paired coverage. Requiring at least three clear dates in each season provides a stricter sensitivity check. The bootstrap intervals are conditional on the paired sample and reflect geographic variation at the chosen block size.

## Comparing years at the same sites

The 2026 run reuses the 2025 site coordinates, land-area weights, and WorldCover labels directly from the published sample. Compare both years on sites with at least two usable dates in each of the four seasonal windows. Recompute the 2025 mean on that shared subset. The between-year difference subtracts the two seasonal changes at each site before aggregation and spatial block resampling. Repeat the analysis with a minimum of three usable dates per window and report the reduction in coverage.

The scene manifests record Sentinel-2 processing baselines 05.11 in 2025 and 05.12 in 2026. The [Copernicus L2A quality report](https://sentiwiki.copernicus.eu/__attachments/1692737/OMPC.CS.DQR.002.03-2026%20-%20i96r0%20-%20S2%20MSI%20L2A%20-%20Data%20Quality%20Report.pdf) documents the update, including changes to how saturated pixels are handled. The comparison uses each scene's published scale and offset. Satellite mix, acquisition dates, and processing version can still differ between years, and two years provide a limited check of recurrence.

## Interpretation

Point sampling covers the country at a coarse geographic scale. Mixed pixels, terrain shadow, viewing and illumination geometry, atmospheric residuals, and changes since the 2021 land-cover map can influence the measurements. Area weights represent the sampled land and do not adjust for cloud-related missingness. Some land-cover classes also have few paired locations.

The [national comparison](../results/visible-color/national-mean.md) converts the pooled visible-band estimate to daylight CIELAB and checks each coordinate against the three production targets for woodland rip-stop No. 225. The [Greek soil benchmark](../results/visible-color/soil-transfer.md) quantifies conversion error on laboratory spectra. Independent ground measurements at satellite overpass times would be needed to estimate the full error on Greek landscape pixels.

### What would answer the original question?

A defensible descriptive comparison would identify the garment, its production period, condition, and measurement uncertainty. One dated specimen can support a statement about that specimen. A statement about a nationwide pattern across decades requires evidence about variation among garments and print runs. Source photographs without a color reference leave illumination, white balance and editing confounded with the fabric color.

Satellite and textile colors would also need a common measurement reference and independent validation of Greek terrain colors against actual overpasses. The difference in spatial scale persists even with good calibration: a satellite pixel averages a footprint seen from above, whereas an observer on the ground sees local surfaces at a different angle. Palette overlap alone answers a descriptive color question. It provides no evidence about how the uniform colors were chosen or their performance in use.

## Next validation

1. The [national robustness checks](../results/2025-2026/sensitivity.md) cover timing, temporal aggregation, removal of points labelled water, and bootstrap block size. Residual shadow effects and independent land-cover labels remain untested.
2. Benchmark source-block-aligned sampling before increasing the sample density.
3. Validate the color conversion on vegetation and mixed-pixel spectra. The [palette analysis](../results/palette-match/README.md) relies on it for tree canopies, where 29 of the 30 nonphysical triplets occur.

## Data sources

- [Copernicus Sentinel-2 L2A processing](https://sentiwiki.copernicus.eu/web/s2-processing), [band resolutions](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/UserGuides/Sentinel2BandsComposites.html), and [Element 84 Earth Search Collection 1](https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md). Contains modified Copernicus Sentinel data 2025–2026.
- [GISCO Countries 2024](https://gisco-services.ec.europa.eu/distribution/v2/countries/countries-2024-units.html) and [administrative boundary use terms](https://ec.europa.eu/eurostat/en/web/gisco/geodata/administrative-units). © EuroGeographics for the administrative boundaries. The source permits noncommercial use with attribution.
- [ESA WorldCover 2021 v200](https://esa-worldcover.org/en/data-access) and [product validation](https://worldcover2021.esa.int/data/docs/WorldCover_PVR_V2.0.pdf). © ESA WorldCover project 2021, CC BY 4.0.
