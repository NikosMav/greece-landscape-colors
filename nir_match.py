"""Compare near-infrared reflectance of Greek landscapes with the fabric's NIR limits.

Camouflage fabric specifications constrain near-infrared reflectance so that the
cloth does not stand out to image intensifiers and NIR-sensitive cameras.
ΠΕΔ-Α-00474 addition LXIX, Table III (PDF p. 156) requires each shade to stay
inside a reflectance band at every wavelength from 780 to 1000 nm. Sentinel-2
band B08 (about 785–900 nm) samples the same region at the same sites and
dates used for the visible-color analysis.
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq

from palette_match import FABRIC, SEASONS, block_bootstrap, delta_e, load_observations

# Table III: reflectance limits in percent for 780–1000 nm.
NIR_LIMITS = {"Light green": (29, 40), "Deep green": (28, 40), "Earthy brown": (24, 38)}
ENVELOPE = (min(low for low, _ in NIR_LIMITS.values()), max(high for _, high in NIR_LIMITS.values()))


def load(results, nir_file=None):
    rows, lab, _, physical, _ = load_observations(results)
    nir_file = nir_file or results / "nir/nir_observations.parquet"
    nir = {(row["year"], row["site_id"], row["season"]): row["nir"]
           for row in pq.read_table(nir_file).to_pylist()}
    values = np.array([nir[row["year"], row["site_id"], row["season"]] for row in rows], dtype=float)
    if np.isnan(values).any():
        raise ValueError("Every visible-color observation needs a matching NIR value.")
    return rows, 100 * values, lab


def shares(rows, nir, mask=None):
    mask = np.ones(len(rows), dtype=bool) if mask is None else mask
    subset = [row for row, keep in zip(rows, mask, strict=True) if keep]
    values = nir[mask]
    result = {"site_seasons": int(mask.sum()),
              "weighted_median_nir_pct": weighted_quantile(values, [row["weight"] for row in subset], .5),
              "below": block_bootstrap(subset, (values < ENVELOPE[0]).astype(float)),
              "inside_any_shade": block_bootstrap(subset, ((values >= ENVELOPE[0]) & (values <= ENVELOPE[1]))
                                                  .astype(float)),
              "above": block_bootstrap(subset, (values > ENVELOPE[1]).astype(float))}
    for shade, (low, high) in NIR_LIMITS.items():
        result[f"inside_{shade.lower().replace(' ', '_')}"] = block_bootstrap(
            subset, ((values >= low) & (values <= high)).astype(float))
    return result


def weighted_quantile(values, weights, q):
    order = np.argsort(values)
    cumulative = np.cumsum(np.asarray(weights, dtype=float)[order])
    return float(np.asarray(values)[order][np.searchsorted(cumulative, q * cumulative[-1])])


def joint_match(lab, nir, threshold):
    """True where one fabric shade is within the ΔE00 threshold and its own NIR limits."""
    distances = delta_e(lab, np.array([FABRIC[shade] for shade in NIR_LIMITS]))
    limits = np.array(list(NIR_LIMITS.values()), dtype=float)
    in_limits = (nir[:, None] >= limits[:, 0]) & (nir[:, None] <= limits[:, 1])
    return ((distances <= threshold) & in_limits).any(axis=1)


def analyse(results, nir_file=None):
    rows, nir, lab = load(results, nir_file)
    fabric = json.loads((results / "palette-match/summary.json").read_text(encoding="utf-8"))
    covers = sorted({row["land_cover"] for row in rows})
    summary = {
        "source": "Sentinel-2 L2A band B08 at the visible-color observation of each site-season",
        "nir_limits_pct": NIR_LIMITS, "envelope_pct": ENVELOPE,
        "all": shares(rows, nir),
        "by_season": {season: shares(rows, nir, np.array([r["season"] == season for r in rows]))
                      for season in SEASONS},
        "by_land_cover": {cover: shares(rows, nir, np.array([r["land_cover"] == cover for r in rows]))
                          for cover in covers if sum(r["land_cover"] == cover for r in rows) >= 40},
        "joint_visible_and_nir": {
            f"same_shade_within_delta_e00_{threshold}_and_its_nir_limits": block_bootstrap(
                rows, joint_match(lab, nir, threshold).astype(float))
            for threshold in (5, 10)},
        "visible_reference": {key: fabric["palettes"]["fabric"]["score"][key]
                              for key in ("share_within_5", "share_within_10")},
    }
    return summary, (rows, nir, lab)


def plot(summary, state, output):
    rows, nir, _ = state
    weights = np.array([row["weight"] for row in rows])
    fig, ax = plt.subplots(figsize=(9.6, 4.6), facecolor="#faf8f3")
    fig.subplots_adjust(left=.08, right=.97, top=.78, bottom=.14)
    fig.text(.08, .94, "In near-infrared, the fabric limits fit most of Greece", fontsize=17, weight="bold")
    fig.text(.08, .875, "Sentinel-2 B08 surface reflectance at the same 1,340 site-seasons, "
             "with the ΠΕΔ-Α-00474 Table III limits (780–1000 nm)", fontsize=10, color="#4a4943")
    ax.set_facecolor("#faf8f3")
    bins = np.arange(0, 66, 1.5)
    for season, label, color in [("spring", "April–May", "#27766d"), ("summer", "July–August", "#ad5a32")]:
        mask = np.array([row["season"] == season for row in rows])
        ax.hist(nir[mask], bins=bins, weights=100 * weights[mask] / weights[mask].sum(), histtype="step",
                linewidth=2, color=color, label=label)
    for i, (shade, (low, high)) in enumerate(NIR_LIMITS.items()):
        ax.plot([low, high], [-1.2 - 1.1 * i] * 2, color="#403d36", linewidth=4, solid_capstyle="butt")
        ax.text(high + .8, -1.2 - 1.1 * i, shade, va="center", fontsize=8, color="#403d36")
    ax.axvspan(*ENVELOPE, color="#8f8d84", alpha=.12, zorder=0)
    share = summary["all"]["inside_any_shade"]
    top = 1.18 * ax.get_ylim()[1]
    ax.text(ENVELOPE[0] + .5, .97 * top,
            f"{100 * share['estimate']:.0f}% of land-area weight inside the fabric limits "
            f"({100 * share['ci95'][0]:.0f}–{100 * share['ci95'][1]:.0f}%)", fontsize=8.5, color="#403d36", va="top")
    ax.set(xlim=(0, 65), ylim=(-4.6, top), xlabel="Near-infrared reflectance (%)",
           ylabel="Share of land-area weight (%)")
    ax.set_yticks([tick for tick in ax.get_yticks() if 0 <= tick <= top])
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--nir", type=Path, help="B08 observations from fetch_nir.py; defaults to the published file")
    parser.add_argument("--output", type=Path, default=Path("runs/nir"))
    args = parser.parse_args()
    summary, state = analyse(args.results, args.nir)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                              encoding="utf-8")
    plot(summary, state, args.output / "nir_envelope.png")
    print(json.dumps(summary["all"], indent=1))
