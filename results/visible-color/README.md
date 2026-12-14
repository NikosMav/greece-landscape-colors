# How much color can three Sentinel-2 bands recover?

> **In short:** a satellite measures red, green and blue light differently from the human eye, so its readings need converting. Tested on 8,192 measured outdoor spectra from Portugal, a fitted conversion has a typical error of about ΔE 3, against about 5 for treating the bands as a normal photo. [Glossary](../../docs/glossary.md)

The landscape analysis uses visible-band reflectance. A photograph of a textile records a different set of spectral responses. This benchmark estimates one part of that gap by comparing simulated Sentinel‑2 band values to CIE daylight colors computed from measured outdoor spectra.

![Median and 90th-percentile color error for the direct sRGB and fitted conversions on three Sentinel-2 platforms](color_error.png)

| Sentinel-2 platform | Direct sRGB median | Fitted median | Direct sRGB 90th percentile | Fitted 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| A | 5.12 | 2.95 | 10.67 | 6.56 |
| B | 5.11 | 2.94 | 10.62 | 6.55 |
| C | 4.96 | 2.88 | 10.31 | 6.40 |

Errors use CIEDE2000 (ΔE00), with smaller values meaning closer colors under the reference conditions. The fit lowered the median error at 10 of 12 held-out location groups on each platform. The errors were higher for two groups, Nogueiró and Ribeira, than with direct sRGB. The three platforms use the same reference spectra, so they do not provide independent field tests.

The [Greek soil follow-up](soil-transfer.md) adds a published three-band conversion and tests transfer on 928 independent Greek soil spectra.

## How the benchmark works

1. Take 512 spectra from each of 16 evenly spaced scene IDs in version 3 of *Fifty hyperspectral reflectance images of outdoor scenes*. Sample without replacement from spectra within the interval [0, 1] and exclude all-zero pixels. The 8,192 sampled spectra span 12 location groups in Portugal, including related views grouped by the published scene key.
2. Interpolate the 10 nm spectra to 1 nm over the observed 400–720 nm range. Compute reference XYZ under the CIE D65 illuminant and the 1931 2° observer. The covered range contains over 99.6% of each D65-weighted CIE response integral and all of the tabulated visible-band sensor response integral at the reported precision.
3. Simulate B04, B03, and B02 by weighting each spectrum with the official platform-specific Sentinel‑2 response functions. The simulation uses the response curves as normalized weights and has no atmosphere, noise, or pixel mixing.
4. Compare a direct linear-sRGB interpretation with a 3 × 3 least-squares map from the three bands to XYZ. Fit one model per platform and hold out an entire named location group in each fold. Compute ΔE00 in CIE Lab from the held-out predictions. The pooled summaries weight scenes equally.

## What this means for the textile comparison

These figures measure error on Portuguese reference spectra under an idealized sensor model. They give no field accuracy guarantee for real Sentinel‑2 pixels in Greece. Atmospheric correction, view and illumination geometry, and within-pixel mixing can affect the comparison. Any numerical textile result needs independent field color measurements, a documented swatch with calibrated visible measurements, and an uncertainty estimate for both inputs. This benchmark contains no textile measurements or match scores.

## Reproduce

```bash
python -m pip install -r requirements-color.txt
python validate_visible_color.py
```

The first run downloads about 322 MB of reference inputs, verifies checksums, and caches the files locally. The published [summary](summary.json) records the scene IDs, file checksums, and scores for each held-out group.

## Sources

- Foster, Amano and Nascimento, [Fifty hyperspectral reflectance images of outdoor scenes, version 3](https://doi.org/10.48420/14877285.v3). See also [Foster and Reeves, 2022](https://doi.org/10.1098/rspb.2021.2483).
- ESA, [Sentinel-2 Spectral Response Functions, version 4.0](https://sentiwiki.copernicus.eu/web/document-library). Version 4 corresponds to the atlas’s pre-05.13 product baselines.
- CIE, [1931 2° standard colorimetric observer](https://doi.org/10.25039/CIE.DS.xvudnb9b) and [standard illuminant D65](https://doi.org/10.25039/CIE.DS.hjfjmt59).
