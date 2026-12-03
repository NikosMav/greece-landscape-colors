# The national mean and the woodland textile specification

The estimated mean color of the sampled Greek landscape sits within the range spanned by the three prescribed textile shades on each CIELAB axis separately. This establishes broad consistency in lightness and color coordinates for a single national average. A point can lie inside those three ranges without coinciding with any of the shades. The result gives no estimate of the fraction of landscapes that resemble the print.

## The textile reference

Greek Armed Forces specification ΠΕΔ-Α-00474, edition 3, addition LXIX, section 4.1, Table I defines light green, deep green and earthy brown for woodland rip-stop No. 225. The table gives nominal production targets. The source does not establish that a particular issued garment, the historic pattern in every production year, or the newer uniform announced in 2023 uses precisely these targets. [Official textile specification](https://prodiagrafes.army.gr/wp-content/uploads/ΠΕΔ-Α-00474-Υφάσματα-Έκδ.3.pdf)

## The landscape estimate

The 335 sites with paired observations in both years each contribute four seasonal triplets. We averaged those four triplets equally at each site and then averaged sites using their grid-cell land-area weights. The resulting red, green and blue band reflectances were 8.72%, 8.49% and 5.40%. These observations cover April–May and July–August of 2025 and 2026.

We applied the white-normalized Sovdat band-to-XYZ matrix from the [published benchmark](soil-transfer.json) to that mean, then converted XYZ to Lab using the benchmark's truncated D65 white and 1931 2° observer. The resulting landscape mean was **L* 33.40, a* −0.76, b* +16.29**. Applying each of the three published unconstrained Portugal-fit matrices to the same pooled triplet gave L* 33.60–33.62, a* −0.02 to +0.01 and b* +12.45 to +13.05. All four estimates fall between the Table I extrema on each axis. These are conversion sensitivity checks on the same observations.

## Limits

The specification describes diffuse D65 illumination for textile measurements. Its viewing-angle instruction describes instrument geometry and does not by itself identify a CIE standard observer. The textile reference and the satellite estimate therefore support an approximate descriptive comparison. A national mean also discards color frequencies and local variation. No fabric area proportions, field color measurements or observer trials enter this calculation.
