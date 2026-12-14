# Do Greek landscapes match the Greek camouflage uniform?

[![Tests](https://github.com/NikosMav/greece-landscape-colors/actions/workflows/tests.yml/badge.svg)](https://github.com/NikosMav/greece-landscape-colors/actions/workflows/tests.yml) [![Explorer](https://img.shields.io/badge/explorer-live-27766d)](https://nikosmav.github.io/greece-landscape-colors/) [![License: MIT](https://img.shields.io/badge/license-MIT-4a4943)](LICENSE)

The Greek Army's woodland camouflage uses three official colors: a light green, a deep green and an earthy brown. This project checks how close those colors are to the real ground of Greece.

I measured the color of **335 places across Greece** from Sentinel-2 satellite images. Each place was measured in spring (April–May) and summer (July–August) of 2025 and 2026. I then compared every measurement with the three colors in the army's published fabric specification.

**[Open the interactive map](https://nikosmav.github.io/greece-landscape-colors/)** · [Ελληνική περίληψη](docs/summary-el.md) · [Glossary of terms](docs/glossary.md)

![The color of every measured place in Greece, in spring and in summer](results/palette-match/colors_of_greece.png)

*Each dot is one place, painted in the color the satellite measured there.*

## The short answer

| Question | Answer |
| --- | --- |
| Does the ground of Greece usually match a uniform color? | **No.** Only **6%** of Greek land is a close match for any of the three colors. |
| What color is Greece, then? | **More olive and yellow.** The uniform's deep green is darker and greener than almost every place measured. |
| Could better colors exist? | **Yes.** Three colors picked from the measurements fit Greece about **twice as well** as the uniform's three. Even one average "color of Greece" fits better than the uniform's three colors together. |
| Does the fabric fit in infrared, which night-vision devices see? | **Mostly yes.** **71%** of the land falls inside the fabric's infrared limits. |
| Does the season matter? | **Yes.** In spring only 2% of the land is a close match. In summer, when the ground is drier and brighter, it is 10%. |

## How to read the color numbers

Color difference is measured with **ΔE** ("delta E"). It is a score where 0 means two colors are identical and larger numbers mean they look more different. As a rough guide:

| ΔE | What you would see |
| ---: | --- |
| under 1 | No visible difference. The factory must dye the fabric this close to the official color. |
| 2–3 | A small difference, visible when the two colors sit side by side. |
| 5 | A clear difference. This project uses it as the limit for a "close match". |
| 10 | Obviously different colors. |

The typical place in Greece is **ΔE 9.2** from the nearest uniform color.

![Left: the uniform's colors next to the best-fitting colors of Greece. Middle: how much of Greece lies within each distance. Right: every measured color, with the uniform's three colors marked](results/palette-match/palette_match.png)

*Left: the uniform's three colors, the single average color of Greece, and the three best-fitting colors of Greece. Middle: how much of Greece lies within each ΔE. Right: every measured color (dots) against the uniform's colors. Most of Greece sits above and to the right of the deep green: more yellow and less green.*

## Findings in detail

Each finding has its own page with the full numbers, the method and the limits.

1. **[Landscapes rarely match a uniform color.](results/palette-match/README.md)** The typical place is ΔE 9.2 from the nearest uniform color. Only 1 of 1,340 measurements is within the fabric's factory tolerance.
2. **[The fabric fits in infrared.](results/nir/README.md)** In near-infrared light, 71% of the land falls inside the fabric's limits. Only 3% matches the same uniform color in both visible light and infrared.
3. **[Summer brightened Greece less in 2026 than in 2025.](results/2025-2026/README.md)** At the same 335 places, reflected red light rose by 2.5 points from spring to summer in 2025, and by 1.6 points in 2026. The gap holds under every check I tried. [Checks](results/2025-2026/sensitivity.md)
4. **[The color conversion was tested.](results/visible-color/soil-transfer.md)** On 928 Greek soil samples, the satellite-to-color conversion has a typical error of ΔE 0.8. It has not been tested on plants, so differences below about 3 should not be read as meaningful.

All results are listed in [results/](results/README.md).

## What this does *not* show

- **It does not measure how well the uniform hides a soldier.** Camouflage also depends on the pattern, how much of each color is printed, distance, texture and light. None of these is part of this study.
- **A satellite sees the ground from above.** Each measurement covers a 10 × 10 m square, which mixes leaves, soil and shadow. A person on the ground sees the scene from the side and much closer.
- **The fabric colors come from the published specification**, not from a measured uniform. Real uniforms vary with print run, washing and wear.

## How it works

1. **Pick places.** Split Greece into equal 30 × 30 km squares and pick one random point on land in each. Squares with more land count for more.
2. **Get satellite images.** For each point, find clear-sky Sentinel-2 images from spring and summer of 2025 and 2026, and skip cloudy pixels.
3. **Turn reflected light into color.** Convert the satellite's red, green and blue measurements into the color a person would see in daylight. The conversion is a published method that I tested on reference samples.
4. **Compare with the uniform.** Measure how far each place's color is from each uniform color, and search for the three colors that fit Greece best.
5. **Measure the uncertainty.** Repeat each estimate on 1,999 resampled versions of the map to get a range of plausible values.

```mermaid
flowchart LR
    A[Map of Greece] --> B[335 places<br/>one per 30 km square]
    B --> C[Sentinel-2 images<br/>spring and summer]
    C --> D[Remove clouds<br/>read the pixel]
    D --> E[Convert to<br/>daylight color]
    E --> F[Compare with the<br/>3 uniform colors]
    D --> G[Compare infrared<br/>with fabric limits]
    D --> H[Compare spring<br/>with summer]
```

## Run it yourself

You need Python 3.11 or newer. These commands use the data stored in this repository. After installation they run without an internet connection.

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -r requirements-color.txt
python -m unittest discover -v         # also checks every published number
python palette_match.py --output runs/palette-match
python nir_match.py --output runs/nir
python compare_years.py results/2025 results/2026 runs/2025-2026
```

Every change is tested automatically on Python 3.11, 3.12 and 3.13. The tests recompute the main results and compare them with the published files. [Full guide, including how to download the satellite data again](docs/reproduce.md)

## What is in this repository

| Folder or file | What it does |
| --- | --- |
| [`atlas.py`](atlas.py), [`sources.py`](sources.py) | Pick the places and read the satellite images |
| [`palette_match.py`](palette_match.py) | Compare every place with the uniform colors |
| [`fetch_nir.py`](fetch_nir.py), [`nir_match.py`](nir_match.py) | Read and compare infrared light |
| [`compare_years.py`](compare_years.py), [`seasonal_sensitivity.py`](seasonal_sensitivity.py) | Compare spring with summer, and 2025 with 2026 |
| [`validate_visible_color.py`](validate_visible_color.py), [`compare_visible_color.py`](compare_visible_color.py) | Test the satellite-to-color conversion |
| [`results/`](results/README.md) | Every result, figure and data file |
| [`site/`](site/) | The [interactive map](https://nikosmav.github.io/greece-landscape-colors/) |
| [`docs/`](docs/) | [Glossary](docs/glossary.md), [methods](docs/methods.md), [sources](docs/sources.md), [how to reproduce](docs/reproduce.md) |

## Why I asked

During a week on Lesvos I kept comparing the uniform's colors with the hills around me. I wanted to know whether that impression held for the whole country.

[![Greece from space: tan valleys, dark green mountains and the Aegean islands](docs/images/greece-terra-modis.jpg)](https://science.nasa.gov/earth/earth-observatory/greece-4778/)

*Greece from NASA's Terra satellite, 19 August 2004. Image by Jeff Schmaltz, NASA GSFC. The measurements in this project come from Sentinel-2 in 2025–2026.*

## Data and license

Contains modified Copernicus Sentinel data 2025–2026. © EuroGeographics for the administrative boundaries. © ESA WorldCover project 2021. The fabric colors come from Greek Armed Forces specification ΠΕΔ-Α-00474. [All sources](docs/sources.md) · [Data terms](docs/methods.md#data-sources) · Code under the [MIT License](LICENSE) · [How to cite](CITATION.cff)
