# Glossary

Plain explanations of the terms used in this project, in alphabetical order.

**a\* and b\*.** The two color axes of CIELAB. a\* runs from green (negative) to red (positive). b\* runs from blue (negative) to yellow (positive). An olive or khaki color has a slightly negative a\* and a clearly positive b\*.

**B08.** The Sentinel-2 band that measures near-infrared light, about 785–900 nm, at 10 m resolution.

**Band.** One slice of light that a satellite measures separately, such as red, green, blue or near-infrared.

**Block bootstrap.** A way to estimate uncertainty. The map is cut into blocks of neighboring squares. The analysis is repeated 1,999 times, each time on a random selection of blocks, and the spread of the answers gives the range of plausible values. Using whole blocks respects the fact that neighboring places tend to look alike.

**CIELAB (L\*, a\*, b\*).** A standard way of writing a color as three numbers, designed so that equal steps look roughly equally different to a person. L\* is lightness, from 0 (black) to 100 (white).

**CMC(2:1).** An older color-difference formula used in the textile industry. The fabric specification sets its dyeing tolerance in CMC units, so this project uses it only for that check.

**D65.** The standard "average daylight" light source. Both the fabric and the landscape colors are expressed as they would look under D65.

**ΔE, ΔE00 (CIEDE2000).** A score for how different two colors look. 0 means identical. Under 1 is invisible, about 2–3 is visible side by side, 5 is clearly different and 10 is obviously different. ΔE00 is the modern version of the formula and is used for all main results.

**Fabric specification.** The Greek Armed Forces document ΠΕΔ-Α-00474, which lists the official colors (Table I), the dyeing tolerance (Table II) and the near-infrared limits (Table III) for the woodland camouflage fabric.

**k-medoids.** A method that picks a few real examples that best represent a larger set. Here it picks the three measured colors that are closest, on average, to all the others.

**Land-area weight.** Each place stands for the land in its 30 km grid square. A square that is mostly land counts more than a square that is mostly sea. Percentages such as "6% of Greek land" use these weights.

**Near-infrared (NIR).** Light just beyond red, invisible to the eye but visible to night-vision devices and many cameras. Green leaves reflect it strongly. Camouflage fabric is designed to reflect a set amount of it.

**Nonphysical color.** A converted color that cannot exist for a real surface, such as a negative value in one of the color coordinates. It points to a limit of the color conversion. Thirty of 1,340 measurements are nonphysical, mostly under trees.

**Reflectance.** The share of incoming light that a surface reflects, in percent. "Red reflectance rose by 2.5 points" means, for example, that it went from 8% to 10.5%.

**Sentinel-2.** European Union satellites (currently three) that photograph all land every few days, in 13 bands, with pixels down to 10 m.

**Site-season.** One place measured in one season of one year. The 335 places × 2 seasons × 2 years give 1,340 site-seasons.

**WorldCover.** An ESA map from 2021 that labels every 10 m of land as tree cover, shrubland, grassland, cropland, built-up and so on. It provides the land-cover groups in the results.
