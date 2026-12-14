# Is the satellite-to-color conversion accurate on Greek soils?

> **In short:** yes, for bare soil. On 928 Greek soil samples measured in a laboratory, the published conversion used in this project has a typical error of ΔE 0.8, which is barely visible. It has not been tested on plants or mixed pixels. [Glossary](../../docs/glossary.md)

The [first benchmark](README.md) measured how well three Sentinel-2 bands could recover daylight color from hyperspectral scenes in Portugal. This follow-up adds a published conversion and tests all three methods on **928 Greek soil spectra** that were kept out of fitting.

## Results

CIEDE2000 color differences (ΔE00) for the simulated Sentinel‑2A bands. Lower error means closer agreement with the color computed from the full visible spectrum.

| Evaluation set | Metric | Direct linear sRGB | Sovdat ASTER, white-normalized | Portugal-fitted XYZ |
| --- | --- | ---: | ---: | ---: |
| Portugal outdoor scenes, held out by location | Median | 5.12 | 4.05 | **2.95** |
| Portugal outdoor scenes, held out by location | 90th percentile | 10.67 | 9.61 | **6.56** |
| Greek lab soils, held out as a dataset | Median | 2.70 | **0.76** | 1.32 |
| Greek lab soils, held out as a dataset | 90th percentile | 3.24 | 2.32 | **1.72** |

The Portugal-fitted model gives the lowest median and 90th-percentile errors on the Portuguese scenes. On the Greek soils, the published mapping gives the lowest median and the Portugal-fitted model gives the lowest 90th percentile. The same rankings hold for the simulated Sentinel‑2B and 2C bands. The [machine-readable results](soil-transfer.json) include all three platforms, scores by Portuguese location, and the input checksums.

## Does the choice of white normalization change the ranking?

The original comparison above adapts the published Sovdat matrix to the benchmark white while allowing the Portugal fit to choose its own white response. All errors are scored against the same D65 reference. As a sensitivity check, we also rescaled each XYZ output of **every** conversion so that a spectrally flat unit reflector maps to the benchmark white. For the Portuguese folds this uses each training fold’s matrix. The normalization uses no soil measurements.

| Sentinel-2A, all methods white-normalized | Direct linear sRGB | Sovdat ASTER | Portugal-fitted XYZ |
| --- | ---: | ---: | ---: |
| Portugal outdoor median / 90th percentile | 5.14 / 10.67 | 4.05 / 9.61 | **3.00 / 5.99** |
| Greek soil median / 90th percentile | 2.63 / 3.21 | **0.76 / 2.32** | 2.62 / 3.04 |

The adapted Sovdat mapping retains the lowest typical error on soils in both comparisons. The upper-tail ranking on soils **reverses** when all methods preserve the neutral reference. This happens on all three platforms. The original 1.72 figure describes the unconstrained Sentinel-2A fit. It gives no general advantage on the hardest soil samples. The 90th percentile also describes a distribution and can refer to different specimens for different models.

## Method

1. Reuse the same 8,192 outdoor spectra and 12 location folds as the first benchmark. Fit a separate three-band-to-XYZ linear model for each platform and each held-out outdoor location. For the Greek test, fit on all Portuguese spectra once per platform.
2. Select the Greece records in Open Soil Spectral Library v1.3 GEO-CRADLE site metadata and join to the reflectance table by sample ID. Verify all 928 records join uniquely and have valid visible reflectance. Interpolate the 2 nm spectra to the common 1 nm grid over 400–720 nm.
3. Use the same platform-specific Sentinel-2 response functions, CIE 1931 2° observer, and D65 reference as the first benchmark. Compute the reference XYZ from each sample's visible spectrum and simulate B04, B03, and B02 from that same spectrum.
4. Compare direct linear sRGB, the fitted XYZ model, and the published three-band ASTER mapping from procedure VIII of Sovdat et al. Use its relative solar-irradiance factors and XYZ coefficients. Normalize each output row of the published XYZ transform to the common D65 perfect-diffuser white. This adapts the transform for the colorimetric test and omits the original display gain, gamma encoding, and tone adjustment. Compute all errors in CIE Lab under the same reference white.

The Greek test covers lab-measured, air-dried, sieved soil. It provides evidence that the Portuguese fit transfers to this material under the simulated sensor model. Real satellite pixels mix surfaces and include uncertainty from atmosphere, view geometry, and illumination. A Greek field matchup is still needed to estimate those effects. The textile side of the project still lacks visible color measurements tied to a documented historical specimen.

## Reproduce

Run from the repository root. The command reuses the first benchmark's input cache and adds about 7.3 MB of soil files.

```bash
python -m pip install -r requirements-color.txt
python compare_visible_color.py
```

By default the summary is written to `runs/visible-color/soil-transfer.json`.

## Sources

- GEO-CRADLE, [Open Soil Spectral Library v1.3 dataset and acquisition metadata](https://docs.soilspectroscopy.org/datasets/Geocradle.html).
- Sovdat, Kadunc, Batič and Milčinski (2019), [Natural color representation of Sentinel‑2 data](https://doi.org/10.1016/j.rse.2019.01.036) and [the authors' procedure VIII coefficients](https://github.com/sentinel-hub/natural-color/blob/757b51322928617f92133bb543fd399b61351454/scripts/aster_3x3_no_gamma.js).
- [Outdoor reference spectra, Sentinel-2 response functions, and CIE standards](README.md#sources).
