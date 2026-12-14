# How often does a place in Greece match a uniform color?

> **In short:** rarely. The typical place is ΔE 9.2 from the nearest of the uniform's three colors, a clearly visible difference. Only 6% of Greek land comes within ΔE 5. Greece is more olive and yellow than the fabric, and three colors picked from the measurements fit about twice as well. [What ΔE means](../../docs/glossary.md)

The [national comparison](../visible-color/national-mean.md) showed that one pooled landscape color falls inside the range of the three woodland fabric shades. This analysis answers the question that comparison left open: **how often does an individual landscape observation come close to one of those shades?**

**Rarely.** Weighted by land area, the typical Greek site-season lies **9.2 ΔE00** from the nearest fabric shade (95% interval 8.9–9.5). Only **6%** of the land-area weight lies within ΔE00 5 of any shade, and a single observation out of 1,340 falls within the specification's own production tolerance. Three colors chosen from the observations themselves reach **4.7 ΔE00**. A single color, the pooled national mean, reaches **8.0** and fits the landscape sample better than all three fabric shades together.

![Palette swatches, cumulative distribution of color differences, and the landscape colors in the a*–b* plane with the three fabric targets](palette_match.png)

## What was compared

| Input | Detail |
| --- | --- |
| Landscape colors | 1,340 site-seasons: the 335 sites paired in both years × April–May and July–August × 2025 and 2026. Each carries one quarter of its grid cell's land-area weight. |
| Color model | The white-normalized Sovdat band-to-XYZ matrix from the [soil benchmark](../visible-color/soil-transfer.md), D65 white, CIELAB. This model is used throughout the project. |
| Fabric targets | ΠΕΔ-Α-00474 ed. 3, addition LXIX, Table I ([PDF p. 154](https://prodiagrafes.army.gr/wp-content/uploads/ΠΕΔ-Α-00474-Υφάσματα-Έκδ.3.pdf#page=154)): light green L* 45.36 a* −2.06 b* 19.01; deep green 24.99, −9.09, 6.72; earthy brown 28.83, 4.24, 12.77. |
| Fabric tolerance | Table II ([PDF p. 155](https://prodiagrafes.army.gr/wp-content/uploads/ΠΕΔ-Α-00474-Υφάσματα-Έκδ.3.pdf#page=155)) accepts lots within CMC(2:1) ΔE 1 of each target, with penalties up to 1.4–1.5. |
| Color difference | CIEDE2000 for all summaries; CMC(2:1) only for the tolerance check, with the fabric target as the standard. |
| Uncertainty | 95% spatial block bootstrap over adjacent 2 × 2 groups of 30 km grid blocks, 1,999 resamples, as in the seasonal analysis. Palettes stay fixed across resamples, so the intervals for the optimal and mean palettes omit the uncertainty of choosing them. |

## Results

| Palette | Colors | Mean ΔE00 to nearest | Within ΔE00 3 | Within ΔE00 5 | Within ΔE00 10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fabric specification | 3 | 9.2 (8.9–9.5) | 1% (1–3) | 6% (4–8) | 70% (64–75) |
| Pooled national mean | 1 | 8.0 (7.5–8.6) | 9% (7–12) | 27% (22–31) | 71% (66–77) |
| Best three observed colors | 3 | 4.7 (4.4–5.0) | 21% (18–24) | 66% (61–70) | 97% (95–98) |

Shares are of total land-area weight; parentheses give 95% block-bootstrap intervals. Only 1 of 1,340 observations, carrying 0.03% of the weight, falls within CMC(2:1) ΔE 1 of a fabric target.

**Where the fabric differs.** The best observed palette is olive and yellow-brown: L* 43/34/25 with b* from +15 to +22. The fabric's deep green (a* −9, b* +7) is darker, greener and less yellow than almost all of the sampled ground. The light green and the earthy brown sit at the edge of the main landscape cluster (see the a*–b* panel). Nearest-shade assignments split the land-area weight 23% light green, 33% deep green and 44% earthy brown.

**By season and land cover.** The fabric fits summer slightly better than spring (9.6% vs 2.4% of weight within ΔE00 5), consistent with drier, yellower summer ground. Shrubland and grassland come closest (93% and 81% within ΔE00 10). Tree cover is furthest (59%). A quarter of its observations model as saturated olive with b* above 25, well beyond the most yellow fabric shade (b* 19). Excluding the 30 nonphysical triplets, or keeping only natural and semi-natural cover, changes the fabric's mean distance by less than 0.2.

**The best observed colors are real places.** The palette search picks observed colors rather than synthetic averages. They come from grassland in the Cyclades in spring 2025, shrubland in the Cyclades in summer 2026 and tree cover in northern Greece in summer 2025. `summary.json` gives their coordinates.

## How the optimal palette was found

The search is a weighted k-medoids problem in CIEDE2000. It chooses the three observations that minimize the land-area-weighted mean distance from every observation to its nearest chosen color. A deterministic greedy start plus eight weighted random starts are each refined by exhaustive single-swap search until no swap improves the objective. Using medoids keeps every palette color a measured landscape color and avoids averaging in a space where ΔE00 is not Euclidean. Swap search is a heuristic, so a better three-color palette may exist. The 4.7 shows what three real landscape colors can achieve; it is not the best possible score. The palette is also fitted to the same sample it is scored on, so its score describes this sample and does not predict performance elsewhere.

## Limits

- **Scale and viewpoint.** A 10 m pixel seen from above mixes leaves, soil and shadow. A soldier is seen from the side at much shorter range. The analysis compares mean surface colors, not what an observer would see against a particular background.
- **Conversion error.** On Greek laboratory soils the conversion's median error is 0.76 ΔE00 and its 90th percentile is 2.32. Vegetation and mixed pixels have not been validated, so differences smaller than about 3 should not be interpreted.
- **Observer.** The fabric specification measures with D65 and viewing within 10° of the normal, without naming a CIE standard observer. The landscape colors use the 1931 2° observer.
- **Color only.** Pattern geometry, the area share of each shade, texture, gloss and wear all affect concealment. None enters this calculation, and no statement about the uniform's effectiveness follows from it.

## Reproduce

```bash
python -m pip install -r requirements-color.txt
python palette_match.py --output runs/palette-match
```

The command runs offline from the bundled Parquet samples in about ten seconds. `observations.json` lists every site-season with its Lab coordinates, display color, nearest shade and ΔE00 to each shade. [Near-infrared comparison](../nir/README.md) · [National comparison](../visible-color/national-mean.md)
