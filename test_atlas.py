import unittest
from datetime import date, timedelta

from shapely.geometry import box, mapping

from atlas import choose_candidates, join_seasons, sample_sites
from compare_years import common_sites, compare_group
from seasonal_sensitivity import median_changes
from sources import bins, decode_rgb, representative


class AtlasChecks(unittest.TestCase):
    def test_time_matching_requires_common_bins_in_each_season(self):
        spring = {0: [1, 1, 1], 1: [2, 2, 2], 2: [9, 9, 9]}
        first = {("x", "spring"): spring, ("x", "summer"): {1: [3]*3, 2: [5]*3}}
        second = {("x", "spring"): {0: [1]*3, 1: [2]*3}, ("x", "summer"): {1: [4]*3, 2: [6]*3}}
        self.assertEqual(median_changes("x", [first, second], True).tolist(), [[2.5]*3, [3.5]*3])
        second["x", "summer"] = {0: [4]*3, 1: [6]*3}
        self.assertIsNone(median_changes("x", [first, second], True))
        self.assertIsNotNone(median_changes("x", [first, second], False))

    def test_bins_cover_each_day_once(self):
        first, last = date(2025, 4, 1), date(2025, 5, 31)
        windows = bins(first, last, 4)
        self.assertEqual(windows[0][0], first)
        self.assertEqual(windows[-1][1], last)
        for current, following in zip(windows, windows[1:]):
            self.assertEqual(current[1] + timedelta(days=1), following[0])

    def test_atmospherically_corrected_values_use_offset_after_nodata_check(self):
        band = {"nodata": 0, "scale": 0.0001, "offset": -0.1}
        self.assertEqual(decode_rgb([2000, 900, 1500], [band] * 3), [0.1, -0.01, 0.05])
        self.assertIsNone(decode_rgb([2000, 0, 1500], [band] * 3))

    def test_draw_is_seeded_and_points_stay_on_land(self):
        land = box(23.51, 37.92, 23.83, 38.02)
        sites = sample_sites(land, 10, 2, 5)
        self.assertEqual(sites, sample_sites(land, 10, 2, 5))
        self.assertTrue(all(23.51 < s["lon"] < 23.83 and 37.92 < s["lat"] < 38.02
                            and s["weight_km2"] > 0 for s in sites))

    def test_clear_scene_ranking_uses_footprint(self):
        date_value = "2025-04-01T09:00:00Z"
        items = [
            {"id": "outside", "geometry": mapping(box(24, 38, 25, 39)),
             "cloud_pct": 0, "datetime": date_value},
            {"id": "cloudy", "geometry": mapping(box(23, 37, 24, 38)),
             "cloud_pct": 20, "datetime": date_value},
            {"id": "clear", "geometry": mapping(box(23, 37, 24, 38)),
             "cloud_pct": 10, "datetime": date_value},
        ]
        catalog = [{"season": "spring", "bin": 0, "items": items}]
        tasks, _ = choose_candidates(catalog, [{"site_id": "a", "lon": 23.5, "lat": 37.5}])
        self.assertEqual(list(tasks), ["clear"])

    def test_duplicate_dates_do_not_make_a_pair(self):
        manifest = {
            name: {"season": season, "datetime": day}
            for name, season, day in [
                ("a", "spring", "2025-04-01"), ("b", "spring", "2025-04-01"),
                ("c", "summer", "2025-07-01"), ("d", "summer", "2025-07-03"),
            ]
        }
        observations = [{"scene_id": name, "site_id": "x", "red": 0.15,
                         "green": 0.1, "blue": 0.05} for name in manifest]
        result, = join_seasons([{"site_id": "x"}], observations, manifest)
        self.assertEqual((result["spring_count"], result["summer_count"]), (1, 2))
        self.assertFalse(result["paired"])
        self.assertIn(representative(observations), observations)

    def test_two_year_comparison_uses_the_same_sites_and_weights(self):
        def site(site_id, weight, spring_count, shift):
            bands = {f"{season}_{band}": value for band in ("red", "green", "blue")
                     for season, value in [("spring", .1), ("summer", .1 + shift)]}
            return {"site_id": site_id, "block": "0_0", "lon": 23.7, "lat": 38.0,
                    "weight_km2": weight, "worldcover_code": 30, "land_cover": "Grassland",
                    "spring_count": spring_count, "summer_count": 3, **bands}

        first = [site("a", 1, 3, .1), site("b", 3, 3, .3), site("c", 4, 3, .2)]
        second = [site("c", 4, 1, .9), site("a", 1, 3, .3), site("b", 3, 2, .1)]
        pairs = common_sites(first, second)
        summary = compare_group(pairs, [2025, 2026], minimum_dates=2, seed=47)
        self.assertEqual(summary["shared_sites"], 2)
        self.assertEqual(summary["shared_area_fraction"], .5)
        self.assertAlmostEqual(summary["years"]["2025"]["mean_change"]["red"], .25)
        self.assertAlmostEqual(summary["difference"]["mean_change"]["red"], -.1)
        stricter = compare_group(pairs, [2025, 2026], minimum_dates=3, seed=47)
        self.assertEqual(stricter["shared_sites"], 1)
        self.assertAlmostEqual(stricter["difference"]["mean_change"]["red"], .2)
        with self.assertRaisesRegex(ValueError, "metadata differ"):
            common_sites(first, [dict(second[0], lon=24.1), *second[1:]])
