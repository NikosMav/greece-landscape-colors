import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

import nir_match
import palette_match
from compare_years import compare
from fetch_nir import selected_scenes
from landscape_lightness import audit
from seasonal_sensitivity import tie_rule_change
from sources import representative

RESULTS = Path(__file__).parent / "results"


def assert_close_tree(case, actual, expected, path="root"):
    """Compare nested JSON values, allowing floating-point noise across platforms."""
    if isinstance(expected, dict):
        case.assertEqual(set(actual), set(expected), path)
        for key in expected:
            assert_close_tree(case, actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, list):
        case.assertEqual(len(actual), len(expected), path)
        for i, (a, e) in enumerate(zip(actual, expected)):
            assert_close_tree(case, a, e, f"{path}[{i}]")
    elif isinstance(expected, float):
        case.assertAlmostEqual(actual, expected, delta=1e-9 + 1e-7 * abs(expected), msg=path)
    else:
        case.assertEqual(actual, expected, path)


class ColorDifferenceChecks(unittest.TestCase):
    def test_delta_e_is_zero_on_targets_and_positive_elsewhere(self):
        targets = np.array(list(palette_match.FABRIC.values()))
        distances = palette_match.delta_e(targets, targets)
        np.testing.assert_allclose(np.diag(distances), 0, atol=1e-9)
        self.assertTrue(np.all(distances[~np.eye(3, dtype=bool)] > 5))

    def test_cmc_weights_by_the_fabric_target(self):
        # For a neutral reference below L* 16, CMC sets S_L = 0.511. With l = 2 a
        # lightness step of 10 gives 10 / (2 × 0.511). Weighting by the sample
        # (L* 20, S_L ≈ 0.606) would give about 8.26 instead.
        sample, target = np.array([[20.0, 0.0, 0.0]]), np.array([[10.0, 0.0, 0.0]])
        self.assertAlmostEqual(palette_match.delta_e_cmc(sample, target)[0, 0], 10 / (2 * .511), places=6)

    def test_lab_to_hex_maps_white_and_black(self):
        white_xy = palette_match.colour.XYZ_to_xy(np.array([0.9505, 1.0, 1.089]))
        self.assertEqual(palette_match.lab_to_hex([100, 0, 0], white_xy), "#ffffff")
        self.assertEqual(palette_match.lab_to_hex([0, 0, 0], white_xy), "#000000")


class PaletteSearchChecks(unittest.TestCase):
    def test_k_medoids_recovers_separated_clusters(self):
        rng = np.random.default_rng(1)
        centers = np.array([[30, -10, 10], [50, 5, 20], [70, 0, 40]])
        lab = np.vstack([center + rng.normal(0, .5, (20, 3)) for center in centers])
        medoids, cost = palette_match.weighted_k_medoids(lab, np.ones(len(lab)), 3)
        chosen = lab[medoids]
        for center in centers:
            self.assertLess(np.min(np.linalg.norm(chosen - center, axis=1)), 2)
        self.assertLess(cost, 1.5)

    def test_weights_pull_a_single_medoid_toward_heavy_points(self):
        lab = np.array([[30, 0, 0], [31, 0, 0], [70, 0, 0]], dtype=float)
        medoids, _ = palette_match.weighted_k_medoids(lab, np.array([1, 1, 50.0]), 1)
        self.assertEqual(medoids, [2])

    def test_block_bootstrap_brackets_the_weighted_mean(self):
        rows = [{"block": f"{i}_{j}", "weight": 1 + i} for i in range(8) for j in range(8)]
        values = np.array([float(i % 2) for i in range(64)])
        result = palette_match.block_bootstrap(rows, values)
        expected = np.average(values, weights=[row["weight"] for row in rows])
        self.assertAlmostEqual(result["estimate"], expected)
        self.assertLessEqual(result["ci95"][0], expected)
        self.assertGreaterEqual(result["ci95"][1], expected)
        self.assertEqual(result["groups"], 16)


class TieRuleChecks(unittest.TestCase):
    def test_two_dates_resolve_to_the_earliest(self):
        rows = [{"red": .3, "green": .2, "blue": .1, "date": "2025-04-03"},
                {"red": .1, "green": .1, "blue": .1, "date": "2025-05-20"}]
        self.assertIs(representative(rows), rows[0])
        self.assertIs(representative(rows[::-1]), rows[1])

    def test_three_dates_keep_the_closest_to_the_median(self):
        rows = [{"red": v, "green": v, "blue": v} for v in (.1, .2, .9)]
        self.assertIs(representative(rows), rows[1])

    def test_tie_rule_replaces_only_two_date_seasons(self):
        site = {"site_id": "s", "spring_red": .1, "spring_green": .1, "spring_blue": .1,
                "summer_red": .5, "summer_green": .5, "summer_blue": .5}
        year = {("s", "spring"): {0: [.1] * 3, 3: [.3] * 3},
                ("s", "summer"): {0: [.4] * 3, 1: [.5] * 3, 2: [.6] * 3}}
        for rule, spring in (("earliest", .1), ("latest", .3), ("mean", .2)):
            change = tie_rule_change([site], [year], rule)
            np.testing.assert_allclose(change, [[.5 - spring] * 3])


class NirSceneChecks(unittest.TestCase):
    def test_selected_triplet_identifies_its_scene(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            (run / "summary.json").write_text(json.dumps({"settings": {"year": 2025}}))
            site = {"site_id": "a", "lon": 23.0, "lat": 38.0, "paired": True,
                    "spring_selected_date": "2025-04-02", "summer_selected_date": "2025-07-09",
                    "spring_red": .1, "spring_green": .1, "spring_blue": .1,
                    "summer_red": .2, "summer_green": .2, "summer_blue": .2}
            pq.write_table(pa.Table.from_pylist([site, {**site, "site_id": "b", "paired": False}]),
                           run / "paired_sites.parquet")
            observations = [
                {"site_id": "a", "scene_id": "S1", "date": "2025-04-02", "red": .1, "green": .1, "blue": .1},
                {"site_id": "a", "scene_id": "S2", "date": "2025-04-02", "red": .3, "green": .1, "blue": .1},
                {"site_id": "a", "scene_id": "S3", "date": "2025-07-09", "red": .2, "green": .2, "blue": .2},
            ]
            pq.write_table(pa.Table.from_pylist(observations), run / "observations.parquet")
            rows = selected_scenes(run)
        self.assertEqual([(r["season"], r["scene_id"]) for r in rows], [("spring", "S1"), ("summer", "S3")])


class PublishedResultChecks(unittest.TestCase):
    """Recompute headline numbers from the bundled samples, offline."""

    def test_national_mean_color_and_lightness_spread(self):
        summary, _ = audit(RESULTS)
        self.assertEqual(summary["sites"], 335)
        np.testing.assert_allclose(summary["all"]["lab_of_mean_reflectance"], [33.40, -0.76, 16.29], atol=.006)
        self.assertAlmostEqual(summary["all"]["lightness_percentiles"]["10"], 22.63, places=2)
        self.assertAlmostEqual(summary["all"]["lightness_percentiles"]["90"], 42.82, places=2)
        self.assertEqual(summary["flagged_site_seasons"], 30)

    def test_two_year_comparison_matches_the_published_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            compare(RESULTS / "2025", RESULTS / "2026", output)
            fresh = json.loads((output / "summary.json").read_text())
        published = json.loads((RESULTS / "2025-2026/summary.json").read_text())
        assert_close_tree(self, fresh, published)

    def test_palette_match_matches_the_published_summary(self):
        summary, observations, _ = palette_match.analyse(RESULTS)
        published = json.loads((RESULTS / "palette-match/summary.json").read_text(encoding="utf-8"))
        self.assertEqual(len(observations), 1340)
        assert_close_tree(self, json.loads(json.dumps(summary)), published)

    def test_nir_summary_matches_the_published_summary(self):
        summary, _ = nir_match.analyse(RESULTS)
        published = json.loads((RESULTS / "nir/summary.json").read_text(encoding="utf-8"))
        assert_close_tree(self, json.loads(json.dumps(summary)), published)

    def test_joint_match_requires_the_same_shade(self):
        light, brown = palette_match.FABRIC["Light green"], palette_match.FABRIC["Earthy brown"]
        lab = np.array([light, light, brown])
        # 25% suits only earthy brown's NIR limits; 35% suits all three shades.
        nir = np.array([25.0, 35.0, 25.0])
        self.assertEqual(nir_match.joint_match(lab, nir, 1).tolist(), [False, True, True])


if __name__ == "__main__":
    unittest.main()
