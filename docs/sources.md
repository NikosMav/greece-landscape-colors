# What supports each claim?

## The uniform

| Source | What it documents | How this study uses it |
| --- | --- | --- |
| [Greek Armed Forces textile specification, edition 3, PDF p. 154](https://prodiagrafes.army.gr/wp-content/uploads/ΠΕΔ-Α-00474-Υφάσματα-Έκδ.3.pdf#page=154) | ΠΕΔ-Α-00474, addition LXIX, §4.1.1, Table I gives numerical CIELAB targets for three shades of woodland rip-stop No. 225. The Greek names are «Ανοικτό Πράσινο», «Πράσινο Βαθύ» and «Γαιώδες Καστανόχρωμο». | Source for the textile side of the national comparison. Its scope is this fabric specification. Extending it to a particular garment or production year would require evidence tying the garment to the specification. |
| [Hellenic National Defence General Staff, 25 November 2023](https://geetha.mil.gr/nea-stoli-parallagis-gia-tis-enoples-dynameis/) · [Announcement as reported by ERT](https://www.ertnews.gr/roi-idiseon/geetha-nea-stoli-parallagis-gia-to-prosopiko-ton-enoplon-dynameon/) | The announcement describes continuity in the pattern, lighter and earthier shades, and field trials. | Documents the change announced in 2023. The announcement gives neither numerical shade targets nor the original method of color selection. |
| [Camopedia, Greece](https://camopedia.org/index.php/Greece) | This collectors’ reference traces Greek adaptations of French Lizard and illustrates variation among prints. | Historical context for treating “Greek Lizard” as a family of prints. |
| [Joint Forces, *New M24 Greek Lizard Pattern*](https://www.joint-forces.com/kit-camo/84549-new-m24-greek-lizard-pattern-a-brief-glimpse) | A photographic account compares older prints and the newer uniform it calls M24. The author describes a fourth visible tone where printed colors overlap. | A visual description explains why someone might count four tones in a photo. Camera settings, light and image processing affect the colors seen on screen. |

The specification answers “which colors were prescribed for this fabric?” The history of how those numerical values were first chosen remains undocumented in these sources. The national comparison does not measure how often local landscapes match. The [palette analysis](../results/palette-match/README.md) measures that frequency, and the [near-infrared analysis](../results/nir/README.md) uses the NIR limits in Table III. None of these analyses measures how visible someone wearing the uniform would be. [Textile comparison and limits](../results/visible-color/national-mean.md)

## The landscapes and color science

| Evidence | Source | Use in the analysis |
| --- | --- | --- |
| Surface reflectance | [Copernicus Sentinel-2 L2A](https://sentiwiki.copernicus.eu/web/s2-processing) | Repeated measurements in the visible bands at 10 m. The [scene manifests](../results/2025/scene_manifest.json) identify the source imagery for each run. |
| National frame and land cover | [Eurostat GISCO](https://gisco-services.ec.europa.eu/distribution/v2/countries/countries-2024-units.html) · [ESA WorldCover 2021](https://esa-worldcover.org/en/data-access) | GISCO defines the sampled land area. WorldCover supplies the class labels used to examine the effect of including built-up land and cropland. |
| Daylight color conversion | [Sovdat et al., *Remote Sensing of Environment*, 2019](https://doi.org/10.1016/j.rse.2019.01.036) · [CIE D65](https://doi.org/10.25039/CIE.DS.hjfjmt59) | The published conversion estimates perceived daylight color from three bands. The benchmark records the wavelength range, observer and white normalization. |
| Independent reference spectra | [Portuguese outdoor scenes](https://doi.org/10.48420/14877285.v3) · [GEO-CRADLE soil spectra](https://docs.soilspectroscopy.org/datasets/Geocradle.html) | Held-out locations test transfer between outdoor scenes. Greek lab soils provide a separate material test. [Benchmark results](../results/visible-color/soil-transfer.md) |

## Photo credits

The [README](../README.md) pairs a satellite view with a historical uniform photograph. Both images provide context. The numerical analysis uses the archived Sentinel-2 observations and textile specification.

| Photograph | Creator and reuse terms |
| --- | --- |
| [*Greece*, NASA Earth Observatory](https://science.nasa.gov/earth/earth-observatory/greece-4778/) | Jeff Schmaltz, MODIS Land Rapid Response Team, NASA GSFC. Terra MODIS, 19 August 2004. Cropped and resized for the cover. |
| [*71st Airmobile Brigade.jpg*](https://commons.wikimedia.org/wiki/File:71st_Airmobile_Brigade.jpg) | Marcinberet, 12 July 2007. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The date places the photograph before the 2023 announcement. |
