# What is the single average color of Greece?

> **In short:** an olive brown (L\* 33, a\* −1, b\* 16). It falls between the uniform's three colors on every axis. That sounds like a match, but an average can sit between colors that no real place has. The [palette analysis](../palette-match/README.md) checks each place separately and finds few matches. [Glossary](../../docs/glossary.md)

The estimated mean color of the sampled Greek landscape sits within the range spanned by the three prescribed textile shades on each CIELAB axis separately. This establishes broad consistency in lightness and color coordinates for a single national average. A point can lie inside those three ranges without coinciding with any of the shades. The result gives no estimate of the fraction of landscapes that resemble the print. The [palette analysis](../palette-match/README.md) answers that question observation by observation: only 6% of the land-area weight lies within ΔE00 5 of a fabric shade.

## The textile reference

Greek Armed Forces specification ΠΕΔ-Α-00474, edition 3, addition LXIX, section 4.1, Table I defines light green, deep green and earthy brown for woodland rip-stop No. 225. The table gives nominal production targets. The source does not establish that a particular issued garment, the historic pattern in every production year, or the newer uniform announced in 2023 uses precisely these targets. [Official textile specification](https://prodiagrafes.army.gr/wp-content/uploads/ΠΕΔ-Α-00474-Υφάσματα-Έκδ.3.pdf)

## The landscape estimate

The 335 sites with paired observations in both years each contribute four seasonal triplets. We averaged those four triplets equally at each site and then averaged sites using their grid-cell land-area weights. The resulting red, green and blue band reflectances were 8.72%, 8.49% and 5.40%. These observations cover April–May and July–August of 2025 and 2026.

We applied the white-normalized Sovdat band-to-XYZ matrix from the [published benchmark](soil-transfer.json) to that mean, then converted XYZ to Lab using the benchmark's truncated D65 white and 1931 2° observer. The resulting landscape mean was **L* 33.40, a* −0.76, b* +16.29**. Applying each of the three published unconstrained Portugal-fit matrices to the same pooled triplet gave L* 33.60–33.62, a* −0.02 to +0.01 and b* +12.45 to +13.05. All four estimates fall between the Table I extrema on each axis. These are conversion sensitivity checks on the same observations.

The [lightness distribution and conversion check](lightness.md) compare this pooled estimate with individual site-seasons and quantify the effect of excluding physically implausible triplets.

## Which landscapes are represented?

The national sample includes built surfaces. In the 335 matched sites, 11 points carry WorldCover class 50, accounting for 2.33% of the retained grid-cell weight. This class includes buildings, roads and other infrastructure. It is a pixel label from 2021 and cannot identify every point inside city boundaries.

| Landscape definition | Sites | Retained national weight | Mean red (%) | Mean green (%) | Mean blue (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| All paired sites | 335 | 100.00% | 8.72 | 8.49 | 5.40 |
| Exclude built-up pixels | 324 | 97.67% | 8.44 | 8.27 | 5.18 |
| Exclude built-up and permanent water, retain cropland | 322 | 97.65% | 8.44 | 8.27 | 5.18 |
| Natural and semi-natural cover proxy | 300 | 85.16% | 7.85 | 7.91 | 4.90 |

The last row selects tree cover, shrubland, grassland, bare or sparse vegetation, and herbaceous wetland (WorldCover codes 10, 20, 30, 60 and 90). It describes a land-cover subset. Tree crops, plantations and grazed grassland can fall within these classes. Six sites represent bare or sparse vegetation and just one represents herbaceous wetland. [WorldCover product manual](https://worldcover2021.esa.int/data/docs/WorldCover_PUM_V2.0.pdf)

To reproduce the table, use the same paired sites, four seasonal triplets and weights as above. Apply each class filter to the site list, divide the retained weight by the weight of the 335 sites, and recompute each weighted mean using the retained weight as its denominator. Removing built-up pixels reduces mean red reflectance by 0.29 percentage points. Removing cropland as well as built-up pixels and permanent water changes the mean further. The natural/semi-natural subset answers the question about natural scenery; the all-site estimate answers the question about the national sampling frame.

Published studies used different environmental scopes. The Canadian multi-terrain project explicitly selected backgrounds in advance and included an arid/urban test. The UK MTP account includes crops, woodland, grassland and compounds in its description of Helmand. The US universal-pattern requirement explicitly included woodland, desert and urban terrain. Here the landscape definitions are reported separately so readers can see how the scope affects the estimates. These retrospective sensitivity checks describe landscape reflectance. [Canadian project report, p. 3](https://publications.gc.ca/collections/collection_2022/mdn-dnd/D12-25-2021-8-eng.pdf#page=6) · [UK Ministry of Defence](https://www.gov.uk/government/news/new-camouflage-arrives-in-afghanistan) · [US GAO report](https://www.gao.gov/assets/gao-12-707.pdf)

## Limits

The specification describes diffuse D65 illumination for textile measurements. Its viewing-angle instruction describes instrument geometry and does not by itself identify a CIE standard observer. The textile reference and the satellite estimate therefore support an approximate descriptive comparison. A national mean also discards color frequencies and local variation. No fabric area proportions, field color measurements or observer trials enter this calculation.
