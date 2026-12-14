"""Benchmark visible-band color estimates using independent outdoor reference scenes."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import ZipFile

import colour
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from openpyxl import load_workbook
from scipy.io import loadmat

FIGSHARE = "https://api.figshare.com/v2/articles/14877285/versions/3"
SENTINEL_SRF = (
    "https://sentiwiki.copernicus.eu/__attachments/"
    "a_ece6183b6698587e7ecd9804974bece3d82e39e151aa5aeca9d8fd95e1f1558c/"
    "COPE-GSEG-EOPG-TN-15-0007%20-%20Sentinel-2%20Spectral%20Response%20Functions%202024%20-%204.0.xlsx"
    "?cb=05a866b9653a4d2bc442df394ea6cc7a"
)
CIE = "https://files.cie.co.at/Publications-datasets"
REFERENCES = {
    "srf-v4.xlsx": (SENTINEL_SRF, "05a866b9653a4d2bc442df394ea6cc7a"),
    "cmf.csv": (f"{CIE}/CIE_xyz_1931_2deg.csv", "17cca777db64b17170f06f67ce9d3ab7"),
    "d65.csv": (f"{CIE}/CIE_std_illum_D65.csv", "03d4eb9b837c60671627c946fb534deb"),
}
# Sixteen evenly spaced scene IDs. Repeated location names from the published
# scene key share a validation fold.
SITES = {
    1: "Brufe", 4: "Pine Trees", 8: "Gualtar", 11: "Sameiro", 14: "Vila Verde",
    17: "Gualtar", 21: "Tibães", 24: "Nogueiró", 27: "Sameiro", 30: "Braga",
    34: "Ribeira", 37: "Ruivães", 40: "Ruivães", 43: "Sameiro", 47: "Bom Jesus", 50: "Tenões",
}
CAMERAS = ("S2A", "S2B", "S2C")
BANDS = ("B4", "B3", "B2")
WL = np.arange(400, 721)
MEASURED_WL = np.arange(400, 721, 10)
SPECTRA_PER_SCENE = 512
SEED = 2026


def md5(path):
    with path.open("rb") as stream:
        return file_digest(stream, "md5").hexdigest()


def fetch(path, urls, checksum):
    if path.is_file() and md5(path) == checksum:
        return
    error = None
    for url in urls:
        staging = None
        try:
            with (urlopen(url, timeout=90) as response,
                  NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", delete=False) as temp):
                staging = Path(temp.name)
                temp.write(response.read())
            if md5(staging) != checksum:
                raise ValueError(f"Checksum mismatch for {path.name}")
            staging.replace(path)
            return
        except (OSError, ValueError) as exc:
            error = exc
        finally:
            if staging is not None:
                staging.unlink(missing_ok=True)
    raise RuntimeError(f"Could not verify {path.name}") from error


def download_inputs(cache):
    cache.mkdir(parents=True, exist_ok=True)
    metadata = cache / "figshare-v3.json"
    if not metadata.exists():
        with urlopen(FIGSHARE, timeout=30) as response:
            metadata.write_bytes(response.read())
    article = json.loads(metadata.read_text())
    if article["doi"] != "10.48420/14877285.v3":
        raise ValueError("The cached source manifest is for a different dataset version.")
    by_name = {entry["name"]: entry for entry in article["files"]}
    files = {name: ([url], checksum) for name, (url, checksum) in REFERENCES.items()}
    for scene in SITES:
        name = f"hsi_{scene}.zip"
        item = by_name[name]
        urls = [item["download_url"], f"https://figshare.com/ndownloader/files/{item['id']}"]
        files[name] = (urls, item["computed_md5"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda entry: fetch(cache / entry[0], *entry[1]), files.items()))
    return {name: {"url": urls[0], "md5": checksum} for name, (urls, checksum) in files.items()}


def sample_spectra(cache):
    spectra, sites, counts = [], [], {}
    for scene, site in SITES.items():
        stem = f"hsi_{scene}"
        with ZipFile(cache / f"{stem}.zip") as archive:
            array = loadmat(BytesIO(archive.read(f"{stem}.mat")))["hsi"]
        pixels = array.reshape(-1, len(MEASURED_WL))
        valid = np.flatnonzero(np.all((pixels >= 0) & (pixels <= 1), axis=1)
                               & np.any(pixels > 0, axis=1))
        rng = np.random.default_rng(SEED + scene)
        sample = rng.choice(valid, SPECTRA_PER_SCENE, replace=False)
        spectra.extend(np.interp(WL, MEASURED_WL, pixels[index]) for index in sample)
        sites.extend([site] * len(sample))
        counts[stem] = {"site": site, "valid_pixels": len(valid), "total_pixels": len(pixels)}
    return np.asarray(spectra), np.asarray(sites), counts


def cie_weights(cache):
    cmf = np.loadtxt(cache / "cmf.csv", delimiter=",")
    d65 = np.loadtxt(cache / "d65.csv", delimiter=",")
    weighted = cmf[:, 1:] * np.interp(cmf[:, 0], d65[:, 0], d65[:, 1])[:, None]
    visible = (cmf[:, 0] >= WL[0]) & (cmf[:, 0] <= WL[-1])
    assert np.array_equal(cmf[visible, 0], WL)
    weights = weighted[visible].copy()
    weights[[0, -1]] /= 2
    retained = weights.sum(axis=0) / np.trapezoid(weighted, cmf[:, 0], axis=0)
    return weights / weights[:, 1].sum(), retained


def sensor_weights(cache):
    workbook = load_workbook(cache / "srf-v4.xlsx", read_only=True, data_only=True)
    try:
        for camera in CAMERAS:
            rows = iter(workbook[f"Spectral Responses ({camera})"].values)
            header = next(rows)
            columns = [header.index(f"{camera}_SR_AV_{band}") for band in BANDS]
            data = np.array([[row[0], *(row[i] for i in columns)]
                             for row in rows if isinstance(row[0], (int, float))])
            response = np.column_stack([np.interp(WL, data[:, 0], band, left=0, right=0)
                                        for band in data[:, 1:].T])
            response[[0, -1]] /= 2
            integral = response.sum(axis=0)
            retained = integral / np.trapezoid(data[:, 1:], data[:, 0], axis=0)
            yield camera, response / integral, retained
    finally:
        workbook.close()


def fit_xyz(features, reference_xyz):
    matrix, _, rank, _ = np.linalg.lstsq(features, reference_xyz, rcond=None)
    if rank < features.shape[1]:
        raise ValueError("Rank-deficient training spectra")
    return matrix


def predict_held_out(features, reference_xyz, sites, white=None):
    predicted = np.empty_like(reference_xyz)
    for site in sorted(set(sites)):
        test = sites == site
        matrix = fit_xyz(features[~test], reference_xyz[~test])
        if white is not None:
            matrix = matrix * (white / matrix.sum(axis=0))
        predicted[test] = features[test] @ matrix
    return predicted


def color_errors(predictions, reference_xyz, white):
    white_xy = colour.XYZ_to_xy(white)
    target_lab = colour.XYZ_to_Lab(reference_xyz, white_xy)
    return {method: colour.delta_E(colour.XYZ_to_Lab(xyz, white_xy), target_lab, method="CIE 2000")
            for method, xyz in predictions.items()}


def score(features, reference_xyz, sites, white):
    return color_errors({
        "linear_srgb": features @ colour.RGB_COLOURSPACES["sRGB"].matrix_RGB_to_XYZ.T,
        "fitted_xyz": predict_held_out(features, reference_xyz, sites),
    }, reference_xyz, white)


def stats(errors):
    return {"count": len(errors), "median_delta_e00": round(float(np.median(errors)), 4),
            "p90_delta_e00": round(float(np.percentile(errors, 90)), 4)}


def plot_errors(cameras, output):
    fig = Figure(figsize=(8.2, 4), facecolor="#faf8f3")
    FigureCanvasAgg(fig)
    axes = fig.subplots(1, 2, sharey=True)
    fig.subplots_adjust(left=.12, right=.95, top=.7, bottom=.22, wspace=.2)
    fig.text(.06, .93, "Three bands approximate daylight color", fontsize=17, weight="bold")
    fig.text(.06, .847, "Color error on held-out outdoor locations in Portugal", fontsize=10, color="#4a4943")
    indices = np.arange(len(cameras))
    for ax, metric, title in zip(axes, ("median_delta_e00", "p90_delta_e00"), ("Median error", "90th percentile")):
        ax.set(facecolor="#faf8f3", title=title, xlabel="Color difference (ΔE00)", xlim=(0, 12))
        ax.grid(axis="x", color="#dfddd4", linewidth=.8, zorder=0)
        ax.tick_params(axis="both", length=0, labelsize=9)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for method, label, color, offset in [("linear_srgb", "Direct linear sRGB", "#ad5a32", -.14),
                                             ("fitted_xyz", "Fitted XYZ", "#27766d", .14)]:
            values = [entry["pooled"][method][metric] for entry in cameras.values()]
            ax.barh(indices + offset, values, height=.23, color=color, label=label, zorder=2)
            for value, row in zip(values, indices + offset):
                ax.text(value + .15, row, f"{value:.1f}", color="#403d36", va="center", fontsize=8)
    axes[0].set_yticks(indices, list(cameras))
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper right", bbox_to_anchor=(.96, .85),
               frameon=False, ncols=2, fontsize=8)
    fig.text(.06, .058, "8,192 reference spectra from 16 scenes · 12 held-out location groups", fontsize=8,
             color="#4a4943")
    fig.savefig(output, dpi=170)


def run(cache, output):
    inputs = download_inputs(cache)
    reflectance, sites, sample_counts = sample_spectra(cache)
    cie, visible_xyz = cie_weights(cache)
    xyz = reflectance @ cie
    cameras = {}
    for camera, response, retained in sensor_weights(cache):
        errors = score(reflectance @ response, xyz, sites, cie.sum(axis=0))
        cameras[camera] = {
            "response_integral_fraction_within_range": dict(zip(BANDS, retained.round(8))),
            "pooled": {method: stats(values) for method, values in errors.items()},
            "held_out_sites": {site: {method: stats(values[sites == site]) for method, values in errors.items()}
                               for site in sorted(set(sites))},
        }
    output.parent.mkdir(parents=True, exist_ok=True)
    results = {"wavelength_range_nm": [int(WL[0]), int(WL[-1])], "random_seed": SEED,
               "spectra_per_scene": SPECTRA_PER_SCENE, "sample_counts": sample_counts,
               "cie_integral_fraction_within_range": dict(zip("XYZ", visible_xyz.round(8))),
               "platforms": cameras, "input_files": inputs}
    output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    plot_errors(cameras, output.with_name("color_error.png"))
    for camera, result in cameras.items():
        print(camera, result["pooled"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("runs/color-inputs"))
    parser.add_argument("--output", type=Path, default=Path("runs/visible-color/summary.json"))
    args = parser.parse_args()
    run(args.cache, args.output)
