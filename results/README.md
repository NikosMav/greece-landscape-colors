# Results

Each folder answers one question. Start with the first two rows.

| Question | Short answer | Page |
| --- | --- | --- |
| How often does a place in Greece match a uniform color? | Rarely. Only 6% of the land is within ΔE 5. | [palette-match](palette-match/README.md) |
| Does the fabric match Greece in near-infrared? | Mostly. 71% of the land is inside the fabric's limits. | [nir](nir/README.md) |
| Did summer change Greece the same way in 2025 and 2026? | No. The summer brightening was smaller in 2026. | [2025-2026](2025-2026/README.md) |
| Does that difference survive other ways of measuring it? | Yes, under every check tried. | [2025-2026/sensitivity](2025-2026/sensitivity.md) |
| What is the single average color of Greece? | An olive brown, L\* 33, a\* −1, b\* 16. It lies inside the range of the three uniform colors. | [visible-color/national-mean](visible-color/national-mean.md) |
| How much does that average hide? | A lot. The middle 80% of places range from L\* 23 to 43 in lightness. | [visible-color/lightness](visible-color/lightness.md) |
| How accurate is the satellite-to-color conversion? | Typical error ΔE 0.8 on Greek soils. Not yet tested on plants. | [visible-color/soil-transfer](visible-color/soil-transfer.md) |
| Can three satellite bands recover color at all? | Yes, with a typical error of about ΔE 3 on outdoor scenes. | [visible-color](visible-color/README.md) |
| What did the 2025 run measure? | 356 places, 579 images, 337 places usable in both seasons. | [2025/run-results](2025/run-results.md) |

New to the terms? See the [glossary](../docs/glossary.md).

## Data files

| Folder | Main files |
| --- | --- |
| [2025](2025/), [2026](2026/) | `observations.parquet`: every satellite reading. `paired_sites.parquet`: one row per place. `scene_manifest.json`: the images used. |
| [palette-match](palette-match/) | `observations.json`: every site-season with its color and distance to each uniform color. `summary.json`: all headline numbers. |
| [nir](nir/) | `nir_observations.parquet`: the near-infrared reading for each site-season. |
| [2025-2026](2025-2026/) | `summary.json` and `sensitivity.json`: the year comparison and its checks. |
| [visible-color](visible-color/) | Benchmark scores and the conversion matrices. |
