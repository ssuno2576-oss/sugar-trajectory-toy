"""Scientific regression tests against synthetic frozen-method references.

The golden fixture was calculated from explicit analytic curves using the
reference implementation. It contains no observations from the research orchard.
Run with either unittest or pytest.
"""
from pathlib import Path
import json
import unittest

import numpy as np
import pandas as pd
from scipy.interpolate import make_smoothing_spline

from sugar_trajectory import analyze, analyze_groups
from sugar_trajectory.core import extract_transition

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "synthetic_reference.json").read_text())
TIMES = np.asarray(FIXTURE["times"], dtype=float)
VALUES = np.asarray(FIXTURE["values"], dtype=float)
COMPONENTS = ["Fructose", "Glucose", "Sorbitol", "Sucrose"]


class FrozenMethodParity(unittest.TestCase):
    """Guard against scientifically consequential changes during packaging."""

    def test_synthetic_reference_both_methods_and_detectors(self):
        sample = [0, 200, 700, 1200, 1600, -1]
        for method, expected in FIXTURE["reference"].items():
            with self.subTest(method=method):
                result = analyze(TIMES, VALUES, method=method)
                np.testing.assert_allclose(result.fit["scale"], expected["scale"], rtol=2e-8, atol=1e-9)
                np.testing.assert_allclose(result.fit["location"], expected["location"], rtol=2e-8, atol=1e-9)
                np.testing.assert_allclose(result.profiles["times"][sample], expected["profile_times_sample"], rtol=0, atol=1e-10)
                np.testing.assert_allclose(result.profiles["angle"][sample], expected["profile_angle_sample"], rtol=2e-7, atol=2e-7)
                np.testing.assert_allclose(result.profiles["speed"][sample], expected["profile_speed_sample"], rtol=2e-8, atol=1e-10)
                for name, expected_event in expected["results"].items():
                    event = result.results[name]
                    if expected_event is None:
                        self.assertIsNone(event, name)
                        continue
                    self.assertIsNotNone(event, name)
                    for key, value in expected_event.items():
                        if isinstance(value, bool):
                            self.assertEqual(bool(event[key]), value, f"{name}.{key}")
                        else:
                            self.assertAlmostEqual(event[key], value, delta=2e-6, msg=f"{name}.{key}")

    def test_fixed_edf_is_trace_of_smoother(self):
        result = analyze(TIMES, VALUES, method="natural")
        penalty = float(result.fit["records"][0]["lambda"])
        smoother = make_smoothing_spline(TIMES, np.eye(len(TIMES)), lam=penalty)
        self.assertAlmostEqual(float(np.trace(smoother(TIMES))), 4.0, delta=1e-7)
        # The natural condition applies at the endpoints, not whole end intervals.
        endpoint_d2 = np.column_stack([s.derivative(2)(TIMES[[0, -1]]) for s in result.fit["splines"]])
        np.testing.assert_allclose(endpoint_d2, 0.0, atol=1e-10)

    def test_zero_knot_reference_matches_least_squares_cubic(self):
        result = analyze(TIMES, VALUES, method="fitpack")
        self.assertEqual([r["internal_knots"] for r in result.fit["records"]], [0, 0, 0, 0])
        for column, spline in enumerate(result.fit["splines"]):
            polynomial = np.polynomial.Polynomial.fit(TIMES, VALUES[:, column], 3)
            np.testing.assert_allclose(spline(result.fit["reference_times"]), polynomial(result.fit["reference_times"]), rtol=1e-10, atol=1e-9)

    def test_fitpack_adapts_on_oscillatory_input(self):
        result = analyze(TIMES, np.asarray(FIXTURE["oscillatory_values"]), method="fitpack")
        counts = [r["internal_knots"] for r in result.fit["records"]]
        self.assertTrue(any(n > 0 for n in counts), counts)
        self.assertEqual(result.fit_form, "adaptive_cubic_spline")
        for column, record in enumerate(result.fit["records"]):
            expected_budget = 0.5 * len(TIMES) * np.var(FIXTURE["oscillatory_values"], axis=0, ddof=0)[column]
            self.assertAlmostEqual(record["smoothing_budget"], expected_budget, delta=1e-8)

    def test_positive_component_unit_changes_preserve_directional_summary(self):
        factors = np.array([0.1, 2.5, 100.0, 0.75])
        offsets = np.array([4.0, -10.0, 250.0, 1.0])
        for method in ["fitpack", "natural"]:
            with self.subTest(method=method):
                original = analyze(TIMES, VALUES, method=method)
                changed = analyze(TIMES, VALUES * factors + offsets, method=method)
                np.testing.assert_allclose(original.profiles["angle"], changed.profiles["angle"], rtol=2e-7, atol=2e-6)
                for field in ["onset", "peak", "centroid", "end"]:
                    self.assertAlmostEqual(original.results["angle_W2"][field], changed.results["angle_W2"][field], delta=2e-6)

    def test_stationary_trajectory_is_unresolved(self):
        constant = np.tile([2.0, 8.0, 30.0, 1.0], (len(TIMES), 1))
        for method in ["fitpack", "natural"]:
            with self.subTest(method=method):
                result = analyze(TIMES, constant, method=method)
                self.assertTrue(np.isnan(result.profiles["angle"]).all())
                self.assertTrue(all(event is None for event in result.results.values()))
                summary = result.summary_frame()
                self.assertEqual(len(summary), 4)
                self.assertFalse(summary["resolved"].any())
                self.assertTrue(summary["centroid"].isna().all())

    def test_optional_curvature_does_not_change_directional_result(self):
        full = analyze(TIMES, VALUES, include_curvature=True)
        angular = analyze(TIMES, VALUES, include_curvature=False)
        self.assertNotIn("curvature", angular.profiles)
        self.assertNotIn("kappa_W2", angular.results)
        np.testing.assert_array_equal(full.profiles["angle"], angular.profiles["angle"])
        self.assertEqual(full.results["angle_W2"]["centroid"], angular.results["angle_W2"]["centroid"])


class IntervalSemantics(unittest.TestCase):
    """Independent profiles isolate peak and boundary semantics."""

    def setUp(self):
        self.times = np.linspace(40.0, 175.0, 1351)

    def test_monotone_profile_does_not_get_an_endpoint_peak(self):
        self.assertIsNone(extract_transition(self.times.copy(), self.times))

    def test_zero_profile_has_no_positive_peak(self):
        self.assertIsNone(extract_transition(np.zeros_like(self.times), self.times))

    def test_peak_spacing_is_applied_before_search_range_filter(self):
        # The higher peak just outside W2 suppresses the nearby lower one.
        profile = np.zeros_like(self.times)
        profile[np.argmin(abs(self.times - 99.0))] = 11.0
        profile[np.argmin(abs(self.times - 100.5))] = 10.0
        self.assertIsNone(extract_transition(profile, self.times))

    def test_raw_half_height_and_right_boundary_flag(self):
        # This profile remains above half peak through the right search limit.
        profile = np.maximum(10.0 - 0.1 * abs(self.times - 150.0), 0.0)
        result = extract_transition(profile, self.times)
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result["peak"], 150.0)
        self.assertAlmostEqual(result["threshold"], 5.0)
        self.assertAlmostEqual(result["onset"], 100.0)
        self.assertAlmostEqual(result["end"], 175.0)
        self.assertTrue(result["left_limited"])
        self.assertTrue(result["right_limited"])
        self.assertGreater(result["centroid"], result["onset"])
        self.assertLess(result["centroid"], result["end"])

    def test_finite_gap_breaks_connected_interval(self):
        profile = np.maximum(10.0 - 0.1 * abs(self.times - 150.0), 0.0)
        profile[(self.times >= 155.0) & (self.times <= 156.0)] = np.nan
        result = extract_transition(profile, self.times)
        self.assertAlmostEqual(result["peak"], 150.0)
        self.assertAlmostEqual(result["end"], 154.9)
        self.assertFalse(result["right_limited"])


class DataContract(unittest.TestCase):
    def make_frame(self):
        rows = []
        for replicate, shift in [(1, -1.0), (2, 1.0)]:
            for time, values in zip(TIMES, VALUES + shift):
                rows.append({"Season": "Toy_A", "Replicate": replicate, "DAFB": time, **dict(zip(COMPONENTS, values))})
        return pd.DataFrame(rows)

    def test_group_analysis_averages_replicates_before_fitting(self):
        grouped = analyze_groups(self.make_frame(), methods=("fitpack",))
        actual = grouped[("Toy_A", "fitpack")]
        expected = analyze(TIMES, VALUES, method="fitpack")
        np.testing.assert_allclose(actual.fit["values_observed"], VALUES, atol=1e-12)
        np.testing.assert_allclose(actual.profiles["angle"], expected.profiles["angle"], rtol=2e-7, atol=2e-6)

    def test_duplicate_replicate_date_is_rejected(self):
        frame = self.make_frame()
        with self.assertRaises(ValueError):
            analyze_groups(pd.concat([frame, frame.iloc[[0]]], ignore_index=True))

    def test_incomplete_replicate_panel_is_rejected(self):
        frame = self.make_frame().iloc[1:].copy()
        with self.assertRaises(ValueError):
            analyze_groups(frame)

    def test_missing_component_value_is_rejected(self):
        values = VALUES.copy()
        values[4, 2] = np.nan
        with self.assertRaises(ValueError):
            analyze(TIMES, values)

    def test_duplicate_and_nonfinite_times_are_rejected(self):
        for bad in [np.concatenate(([30.0], TIMES[:-1])), np.where(TIMES == 90.0, np.nan, TIMES)]:
            with self.subTest(times=bad):
                with self.assertRaises(ValueError):
                    analyze(bad, VALUES)

    def test_insufficient_observation_support_is_rejected(self):
        # The detector uses forward derivatives beyond 175, so 165 is insufficient.
        with self.assertRaises(ValueError):
            analyze(TIMES[:-1], VALUES[:-1])


if __name__ == "__main__":
    unittest.main()
