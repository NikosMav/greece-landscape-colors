# Does the fabric match Greece in near-infrared?

> **In short:** mostly yes. Near-infrared is light just beyond red that night-vision devices see. The fabric must reflect 24–40% of it, and 71% of Greek land does the same. But only 3% of the land matches the same uniform color in both visible light and infrared. [Glossary](../../docs/glossary.md)

Camouflage fabric is specified beyond visible color. Night-vision devices and NIR-sensitive cameras see reflected light from about 700 to 1000 nm, where green leaves are bright and many dyes are dark. Table III of the same specification ([PDF p. 156](https://prodiagrafes.army.gr/wp-content/uploads/ΠΕΔ-Α-00474-Υφάσματα-Έκδ.3.pdf#page=156)) therefore requires each woodland shade to reflect a set share of light at every wavelength from 780 to 1000 nm.

| Fabric shade | Required NIR reflectance |
| --- | ---: |
| Light green (base) | 29–40% |
| Deep green (print) | 28–40% |
| Earthy brown (print) | 24–38% |

Sentinel-2 band B08 (about 785–900 nm, 10 m) covers most of that range. We read B08 from the exact scene behind every visible-color observation used in the [palette analysis](../palette-match/README.md), so both comparisons use the same pixels on the same dates.

**In near-infrared the fabric fits most of Greece.** The land-area-weighted median NIR reflectance is **29.0%**. **71%** of the weight lies inside the union of the three limits, 24–40% (95% interval 66–76%). 19% is darker and 10% brighter. Shrubland fits best: 84% of its weight lies inside, and none exceeds 40%. Cropland is the brightest class, with 21% above the limits.

![Distribution of Sentinel-2 B08 reflectance in spring and summer with the three fabric NIR ranges](nir_envelope.png)

| Group | Site-seasons | Median NIR | Below 24% | Inside 24–40% | Above 40% |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 1,340 | 29.0% | 19% (15–22) | 71% (66–76) | 10% (7–14) |
| April–May | 670 | 29.1% | 21% (16–25) | 69% (64–75) | 10% (6–14) |
| July–August | 670 | 28.8% | 17% (12–21) | 73% (67–79) | 11% (7–15) |
| Tree cover | 588 | 28.7% | 21% (16–26) | 67% (61–74) | 12% (7–17) |
| Grassland | 408 | 29.3% | 17% (9–24) | 79% (70–87) | 5% (1–8) |
| Shrubland | 176 | 27.1% | 16% (9–24) | 84% (76–91) | 0% |
| Cropland | 88 | 32.8% | 15% (7–24) | 65% (52–77) | 21% (12–28) |

Parentheses give 95% spatial block-bootstrap intervals over shares of land-area weight. `summary.json` also reports the share inside each individual shade's range.

## Visible and NIR together

The two specifications disagree about Greece. NIR reflectance fits most landscapes, but visible color does not. A joint match requires one fabric shade to be within the color threshold and to have NIR limits that contain the observation's B08 reflectance. Only **3%** of the land-area weight (1.6–4.5%) matches the same shade within ΔE00 5 and inside that shade's NIR limits. Relaxing the color criterion to ΔE00 10 raises this to 43% (38–49%).

## Limits

- **One band against a spectrum.** The specification constrains every wavelength from 780 to 1000 nm. B08 averages roughly 785–900 nm. A landscape inside the limits in B08 could still fall outside them at 950–1000 nm, where soils typically keep rising and vegetation stays flat.
- **Surface reflectance, not instrument readings.** B08 values are Sentinel-2 L2A bottom-of-atmosphere reflectance of a 10 m pixel. The fabric is measured with a laboratory spectrophotometer. Atmospheric correction residuals, terrain illumination and mixed pixels affect the satellite value.
- **Same sample, same caveats.** The 335 sites, weights and dates are those of the visible-color analysis. Pattern geometry and shade proportions are again outside the calculation.

## Reproduce

Reading B08 requires network access. It fetches one STAC item and one 10 m pixel per scene, 648 scenes in total. The analysis runs offline from the bundled Parquet file.

```bash
python nir_match.py --output runs/nir                       # offline, from the published B08 file
python fetch_nir.py results/2025 results/2026 --output runs/nir-fresh   # optional: re-read B08
python nir_match.py --nir runs/nir-fresh/nir_observations.parquet --output runs/nir-fresh
```

`nir_observations.parquet` records the site, season, year, scene, B08 asset URL and reflectance of each observation. `nir_fetch.json` records the catalogue, collection and any failed scenes. There were none.
