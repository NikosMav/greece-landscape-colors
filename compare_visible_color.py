"""Compare three-band daylight color conversions on outdoor and soil spectra."""

import argparse
import csv
import gzip
import json
from pathlib import Path

import colour
import numpy as np

from validate_visible_color import (
    BANDS,
    WL,
    cie_weights,
    color_errors,
    download_inputs,
    fetch,
    fit_xyz,
    predict_held_out,
    sample_spectra,
    sensor_weights,
    stats,
)

OSSL = "https://storage.googleapis.com/soilspec4gg-public/datasets/Geocradle"
SOIL_FILES = {
    "ossl_soilsite_v1.3.csv.gz": "c1519cb369806097adfe2beedbd7f028",
    "ossl_visnir_v1.3.csv.gz": "d67086a6e1c71453f4265a138725b3ea",
}
SAMPLE_ID = "id.layer_local_c"
SOVDAT_SOURCE = (
    "https://github.com/sentinel-hub/natural-color/blob/"
    "757b51322928617f92133bb543fd399b61351454/scripts/aster_3x3_no_gamma.js"
)
# Sovdat et al. (2019), procedure VIII. The columns take B02, B03, B04
# after the published scaling by relative solar irradiance.
SOVDAT_XYZ = np.array([
    [0.268, 0.361, 0.371],
    [0.240, 0.587, 0.174],
    [1.463, -0.427, -0.043],
])
SOLAR_IRRADIANCE = np.array([1.0, 0.939, 0.779])


def load_greek_soils(cache):
    site_file, scan_file = (cache / name for name in SOIL_FILES)
    with gzip.open(site_file, "rt", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    greek_rows = [row for row in rows if row["loc.country_src_txt"] == "Greece"]
    greek_ids = {row[SAMPLE_ID] for row in greek_rows}
    other_ids = {row[SAMPLE_ID] for row in rows if row["loc.country_src_txt"] != "Greece"}
    if not greek_ids or "" in greek_ids or len(greek_ids) != len(greek_rows) or greek_ids & other_ids:
        raise ValueError("Greek GEO-CRADLE soil metadata cannot be joined uniquely.")

    measured_wl = np.arange(WL[0], WL[-1] + 1, 2)
    columns = [f"scan_visnir.{wavelength}_ref" for wavelength in measured_wl]
    samples = {}
    with gzip.open(scan_file, "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            sample_id = row[SAMPLE_ID]
            if sample_id not in greek_ids:
                continue
            if sample_id in samples:
                raise ValueError(f"Duplicate GEO-CRADLE spectrum for {sample_id}.")
            spectrum = np.array([row[col] for col in columns], dtype=float)
            if not (np.all((0 <= spectrum) & (spectrum <= 1)) and np.any(spectrum > 0)):
                raise ValueError(f"Invalid visible reflectance for {sample_id}.")
            samples[sample_id] = np.interp(WL, measured_wl, spectrum)
    if samples.keys() != greek_ids:
        raise ValueError("Missing GEO-CRADLE spectra for Greek soil records.")
    return np.array([samples[sample_id] for sample_id in sorted(greek_ids)])


def sovdat_matrix(white):
    # Reverse the input order to match BANDS, then use the same perfect
    # diffuser white as the D65 reference with no display gain or tone curve.
    mapping = (SOVDAT_XYZ * SOLAR_IRRADIANCE)[:, ::-1].T
    return mapping * (white / mapping.sum(axis=0))


def summarize(features, reference_xyz, fit, neutral_fit, white, sites=None):
    predictions = {
        "linear_srgb": features @ colour.RGB_COLOURSPACES["sRGB"].matrix_RGB_to_XYZ.T,
        "sovdat_aster_white_normalized": features @ sovdat_matrix(white),
        "fitted_xyz": fit,
    }
    errors = color_errors(predictions, reference_xyz, white)
    result = {"pooled": {method: stats(values) for method, values in errors.items()}}
    direct = colour.RGB_COLOURSPACES["sRGB"].matrix_RGB_to_XYZ.T
    shared_white = {
        **predictions,
        "linear_srgb": features @ (direct * (white / direct.sum(axis=0))),
        "fitted_xyz": neutral_fit,
    }
    result["all_methods_white_normalized"] = {
        name: stats(values) for name, values in color_errors(shared_white, reference_xyz, white).items()
    }
    if sites is not None:
        result["held_out_sites"] = {
            site: {method: stats(values[sites == site]) for method, values in errors.items()}
            for site in sorted(set(sites))
        }
    return result


def run(cache, output):
    inputs = download_inputs(cache)
    for name, checksum in SOIL_FILES.items():
        url = f"{OSSL}/{name}"
        fetch(cache / name, [url], checksum)
        inputs[name] = {"url": url, "md5": checksum}

    outdoor, sites, scene_counts = sample_spectra(cache)
    soils = load_greek_soils(cache)
    cie, _ = cie_weights(cache)
    white = cie.sum(axis=0)
    outdoor_xyz = outdoor @ cie
    soil_xyz = soils @ cie

    platforms = {}
    for camera, response, _ in sensor_weights(cache):
        outdoor_bands = outdoor @ response
        soil_bands = soils @ response
        soil_fit = fit_xyz(outdoor_bands, outdoor_xyz)
        platforms[camera] = {
            "portuguese_outdoor": summarize(
                outdoor_bands, outdoor_xyz,
                predict_held_out(outdoor_bands, outdoor_xyz, sites),
                predict_held_out(outdoor_bands, outdoor_xyz, sites, white), white, sites,
            ),
            "greek_lab_soils": summarize(
                soil_bands, soil_xyz, soil_bands @ soil_fit,
                soil_bands @ (soil_fit * (white / soil_fit.sum(axis=0))), white,
            ),
            "portugal_fit_band_to_xyz": soil_fit.tolist(),
        }
    result = {
        "wavelength_range_nm": [int(WL[0]), int(WL[-1])],
        "sentinel_band_order": BANDS,
        "outdoor_scene_counts": scene_counts,
        "greek_lab_soil_samples": len(soils),
        "sovdat_source": SOVDAT_SOURCE,
        "sovdat_white_normalized_band_to_xyz": sovdat_matrix(white).tolist(),
        "platforms": platforms,
        "input_files": inputs,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for camera, platform in platforms.items():
        for dataset in ("portuguese_outdoor", "greek_lab_soils"):
            print(camera, dataset, platform[dataset]["pooled"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("runs/color-inputs"))
    parser.add_argument("--output", type=Path, default=Path("runs/visible-color/soil-transfer.json"))
    args = parser.parse_args()
    run(args.cache, args.output)
