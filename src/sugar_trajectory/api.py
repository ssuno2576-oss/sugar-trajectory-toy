"""Validated public interface for the frozen trajectory calculation."""

from dataclasses import dataclass
from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy.interpolate import make_smoothing_spline

from .core import (
    ANGLE_OFFSET, BASE_GRID, GRID_STEP, LOW_SPEED, SUGARS,
    detector_profiles, extract_transition, fit_curves,
)

METHODS = ("fitpack", "natural")
SUMMARY_FIELDS = (
    "onset", "peak", "centroid", "end", "width", "peak_height",
    "prominence", "left_limited", "right_limited",
)


def reference_settings() -> dict[str, Any]:
    """Return a fresh, serializable description of the fixed default method."""
    return {
        "definition": "reference-defaults",
        "degree": 3,
        "fitpack_alpha": 0.5,
        "variance_ddof": 0,
        "natural_edf": 4.0,
        "normalization": "fitted range; no concentration clipping",
        "normalization_grid": [35.0, 175.0, 2000],
        "grid_step_days": GRID_STEP,
        "profile_lower_bound_days": 40.0,
        "profile_upper_bound_days": 175.0,
        "angle_offset_steps": 30,
        "angle_offset_days": ANGLE_OFFSET,
        "speed_floor": LOW_SPEED,
        "angle_definition": "exact unit-vector angle in degrees",
        "peak_distance_steps": 50,
        "peak_distance_days": 50 * GRID_STEP,
        "peak_search": "full valid profile, then window filtering",
        "W1_search_days": [40.0, 80.0],
        "W2_search_days": [100.0, 175.0],
        "interval_rule": "connected segment at least half selected peak height",
        "boundary_interpolation": False,
        "centroid": "profile-weighted mean of interval grid dates",
        "automatic_amplitude_filter": False,
    }


@dataclass
class AnalysisResult:
    """A fitted trajectory, its profiles and resolved or unresolved intervals.

    ``results['angle_W2']`` is a dictionary or ``None``. Boundary-limited
    intervals remain resolved when an internal peak is present. The fitting
    objects and arrays are retained for subsequent figure editing.
    """

    method: str
    component_names: tuple[str, ...]
    fit: dict[str, Any]
    profiles: dict[str, Any]
    results: dict[str, dict[str, Any] | None]

    @property
    def fit_form(self) -> str:
        if self.method == "natural":
            return "natural_cubic_smoothing_spline_edf4"
        if all(r["internal_knots"] == 0 for r in self.fit["records"]):
            return "global_cubic"
        return "adaptive_cubic_spline"

    def summary_frame(self) -> pd.DataFrame:
        """Return one row per detector/window, retaining unresolved cases."""
        rows = []
        for key, result in self.results.items():
            detector, window = key.split("_", 1)
            row = {
                "method": self.method, "fit_form": self.fit_form,
                "detector": detector, "window": window,
                "resolved": result is not None,
            }
            for field in SUMMARY_FIELDS:
                row[field] = result[field] if result is not None else None
            rows.append(row)
        return pd.DataFrame(rows)

    def fit_diagnostics_frame(self) -> pd.DataFrame:
        """Include the actual fit form, knot count and negative fitted values."""
        rows = []
        for index, record in enumerate(self.fit["records"]):
            row = dict(record)
            curve = self.fit["curves"][:, index]
            row.update(
                component=self.component_names[index],
                fit_form=("global_cubic" if record["internal_knots"] == 0
                          else "adaptive_cubic_spline") if self.method == "fitpack"
                         else "natural_cubic_smoothing_spline_edf4",
                fitted_min=float(curve.min()), fitted_max=float(curve.max()),
                negative_fitted_values=bool(np.any(curve < 0)),
                normalization_location=float(self.fit["location"][index]),
                normalization_scale=float(self.fit["scale"][index]),
                constant_fitted_range=bool(np.ptp(curve) <= 1e-12),
            )
            if self.method == "natural":
                row["achieved_edf"] = self.fit["achieved_edf"]
            rows.append(row)
        return pd.DataFrame(rows)


def analyze(
    times: Iterable[float],
    values: Any,
    *,
    method: str = "fitpack",
    component_names: Iterable[str] | None = None,
    include_curvature: bool = True,
) -> AnalysisResult:
    """Analyze one multivariate time series using the reference defaults.

    Parameters
    ----------
    times : increasing one-dimensional sequence
        Dates in DAFB (or the same day coordinate), covering 35 through
        ``175 + ANGLE_OFFSET``. The demonstration uses 30--180 every 15 days.
    values : array of shape (n_dates, n_components)
        Finite observations or already aggregated replicate means. At least
        five dates and two components are required. Values are not clipped.
    method : {'fitpack', 'natural'}
        Variance-scaled FITPACK with alpha=0.5, degree=3; or natural EDF 4.
        FITPACK is a global cubic only when its internal knot count is zero.
    component_names : sequence of strings, optional
        Uses the four sugar names for four columns; otherwise generic names.
    include_curvature : bool
        Also calculate the secondary curvature profiles and W1/W2 summaries.
    """
    times = np.asarray(times, dtype=float)
    values = np.asarray(values, dtype=float)
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}; received {method!r}")
    if times.ndim != 1 or times.size < 5:
        raise ValueError("Provide a one-dimensional time array with at least five dates")
    if not np.isfinite(times).all() or np.any(np.diff(times) <= 0):
        raise ValueError("Dates must be finite, unique and strictly increasing")
    if values.ndim != 2 or values.shape[0] != times.size or values.shape[1] < 2:
        raise ValueError("values must have shape (n_dates, n_components), with at least two components")
    if not np.isfinite(values).all():
        raise ValueError("All component observations must be finite; missing values are not imputed")
    if times[0] > 35.0 or times[-1] < 175.0 + ANGLE_OFFSET:
        raise ValueError(
            "The fixed grid requires observations covering 35 through "
            f"{175.0 + ANGLE_OFFSET:.6f} days; use dates such as 30--180. "
            "Extrapolation is not used."
        )
    if component_names is None:
        names = tuple(SUGARS) if values.shape[1] == 4 else tuple(
            f"component_{i + 1}" for i in range(values.shape[1])
        )
    else:
        names = tuple(component_names)
    if (len(names) != values.shape[1] or len(set(names)) != len(names)
            or any(not isinstance(n, str) or not n.strip() for n in names)):
        raise ValueError("Provide one distinct, nonempty component name per values column")
    fit = fit_curves(
        values, times, method=method, alpha=0.5, edf=4,
        degree=3, scaling="minmax", reference_times=BASE_GRID,
    )
    if method == "natural":
        penalty = fit["records"][0]["lambda"]
        basis = make_smoothing_spline(times, np.eye(len(times)), lam=penalty)
        fit["achieved_edf"] = float(np.trace(basis(times)))
    profiles = detector_profiles(fit, upper=175.0, exact=True,
                                 compute_curvature=include_curvature)
    results = {}
    detectors = [("angle", "angle")]
    if include_curvature:
        detectors.append(("kappa", "curvature"))
    for detector, profile_name in detectors:
        for window, bounds in [("W1", (40.0, 80.0)), ("W2", (100.0, 175.0))]:
            results[f"{detector}_{window}"] = extract_transition(
                profiles[profile_name], profiles["times"], bounds, exact=True,
            )
    return AnalysisResult(method, names, fit, profiles, results)


def analyze_groups(
    data: pd.DataFrame,
    *,
    group_col: str = "Season",
    replicate_col: str | None = "Replicate",
    time_col: str = "DAFB",
    component_cols: Iterable[str] = SUGARS,
    methods: Iterable[str] = METHODS,
    include_curvature: bool = True,
) -> dict[tuple[Any, str], AnalysisResult]:
    """Average balanced replicates within each group/date, then analyze.

    With ``replicate_col=None``, input must already contain one row per group
    and date. Duplicate or incomplete replicate panels are rejected rather
    than silently reweighting the mean. No independent-replicate inference or
    between-season hypothesis testing is performed.
    """
    if not isinstance(data, pd.DataFrame) or data.empty:
        raise ValueError("data must be a nonempty pandas DataFrame")
    component_cols = tuple(component_cols)
    methods = tuple(methods)
    if not methods or len(set(methods)) != len(methods) or any(m not in METHODS for m in methods):
        raise ValueError(f"methods must be a nonempty distinct subset of {METHODS}")
    if len(component_cols) < 2 or len(set(component_cols)) != len(component_cols):
        raise ValueError("Provide at least two distinct component columns")
    keys = [group_col, time_col] + ([replicate_col] if replicate_col else [])
    required = keys + list(component_cols)
    if len(set(required)) != len(required):
        raise ValueError("Grouping, replicate, time and component columns must be distinct")
    if not data.columns.is_unique:
        raise ValueError("Input column names must be unique")
    missing = [name for name in required if name not in data.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    frame = data[required].copy()
    if frame[keys].isna().any().any():
        raise ValueError("Group, replicate and time identifiers must not be missing")
    for name in [time_col, *component_cols]:
        frame[name] = pd.to_numeric(frame[name], errors="raise")
    if not np.isfinite(frame[[time_col, *component_cols]].to_numpy(dtype=float)).all():
        raise ValueError("Numeric inputs must be finite; missing values are not imputed")
    if frame.duplicated(keys).any():
        raise ValueError("Duplicate group/replicate/date rows would reweight the mean")
    outputs = {}
    for group, part in frame.groupby(group_col, sort=False, observed=True):
        part = part.sort_values(time_col)
        if replicate_col:
            panels = [set(g[time_col].to_numpy())
                      for _, g in part.groupby(replicate_col, sort=False, observed=True)]
            if any(panel != panels[0] for panel in panels[1:]):
                raise ValueError(f"Group {group!r} has incomplete replicate date panels")
        means = part.groupby(time_col, sort=True, observed=True)[list(component_cols)].mean()
        for method in methods:
            result = analyze(means.index.to_numpy(), means.to_numpy(), method=method,
                             component_names=component_cols, include_curvature=include_curvature)
            result.fit["replicates_per_date"] = part.groupby(time_col, sort=True).size().to_numpy()
            outputs[(group, method)] = result
    return outputs
