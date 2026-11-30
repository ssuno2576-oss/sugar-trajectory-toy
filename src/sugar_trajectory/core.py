"""Reference fitting, direction, curvature and connected-interval rules.

These numerical functions retain the reference calculations. The public
``analyze`` wrapper validates inputs and always uses the exact unit-vector
calculation. The data-specific orchard loader and GCV audit are not included.
"""

from functools import lru_cache
import numpy as np
from scipy.interpolate import UnivariateSpline, make_smoothing_spline
from scipy.optimize import brentq
from scipy.signal import find_peaks, peak_prominences

SUGARS = ("Fructose", "Glucose", "Sorbitol", "Sucrose")
DAFBS = np.arange(30.0, 181.0, 15.0)
BASE_GRID = np.linspace(35.0, 175.0, 2000)
GRID_STEP = float(BASE_GRID[1] - BASE_GRID[0])
ANGLE_OFFSET = 30 * GRID_STEP
LOW_SPEED = 1e-6
EPSILON = 1e-10

def scaling_parameters(values, method):
    if method == "minmax":
        location = values.min(axis=0)
        scale = np.ptp(values, axis=0)
    elif method == "sd":
        location = values.mean(axis=0)
        scale = values.std(axis=0, ddof=0)
    elif method == "iqr":
        location = np.median(values, axis=0)
        scale = np.quantile(values, .75, axis=0) - np.quantile(values, .25, axis=0)
    elif method == "none":
        location = np.zeros(values.shape[1])
        scale = np.ones(values.shape[1])
    else:
        raise ValueError(f"Unknown scaling method {method}")
    return location, np.where(np.abs(scale) > 1e-12, scale, 1.0)


@lru_cache(maxsize=64)
def natural_lambda(times_tuple, edf):
    """Select the penalty so trace(S_lambda) equals the requested fixed EDF."""
    times = np.asarray(times_tuple, dtype=float)
    if not 2 < edf < len(times):
        raise ValueError("Natural-spline EDF must lie between 2 and n")
    identity = np.eye(len(times))

    def objective(log_lambda):
        smoother = make_smoothing_spline(times, identity, lam=10.0 ** log_lambda)
        return np.trace(smoother(times)) - edf

    return float(10.0 ** brentq(objective, -10.0, 11.0, xtol=1e-10))


def fit_curves(values, times=DAFBS, method="fitpack", alpha=.5, edf=4,
               degree=3, scaling="minmax", reference_times=None,
               scale_override=None):
    values = np.asarray(values, dtype=float)
    times = np.asarray(times, dtype=float)
    if values.ndim != 2 or values.shape[0] != len(times):
        raise ValueError("Expected n observations by sugar columns")
    if np.any(np.diff(times) <= 0) or not np.isfinite(values).all():
        raise ValueError("Times must increase and values must be finite")
    if reference_times is None:
        reference_times = BASE_GRID[(BASE_GRID >= times[0]) & (BASE_GRID <= times[-1])]
    reference_times = np.asarray(reference_times, dtype=float)
    if reference_times.min() < times[0] or reference_times.max() > times[-1]:
        raise ValueError("Normalization would extrapolate beyond observations")
    splines, records = [], []
    penalty = natural_lambda(tuple(times), float(edf)) if method == "natural" else None
    for index in range(values.shape[1]):
        observed = values[:, index]
        smoothing_budget = alpha * len(times) * np.var(observed, ddof=0)
        if method == "fitpack":
            spline = UnivariateSpline(times, observed, k=degree, s=smoothing_budget)
            knots = spline.get_knots()
            internal_knots = knots[(knots > times[0]) & (knots < times[-1])]
        elif method == "natural":
            spline = make_smoothing_spline(times, observed, lam=penalty)
            internal_knots = None
        else:
            raise ValueError(f"Unknown fit method {method}")
        prediction = spline(times)
        residual = observed - prediction
        rss = float(np.sum(residual ** 2))
        tss = float(np.sum((observed - observed.mean()) ** 2))
        records.append({
            "sugar_index": index, "method": method, "alpha": alpha if method == "fitpack" else np.nan,
            "fitting_time_axis": "DAFB",
            "edf": edf if method == "natural" else np.nan,
            "lambda": penalty if method == "natural" else np.nan,
            "smoothing_budget": smoothing_budget if method == "fitpack" else np.nan,
            "internal_knots": len(internal_knots) if internal_knots is not None else np.nan,
            "knot_locations": internal_knots.tolist() if internal_knots is not None else [],
            "rss": rss, "rmse": float(np.sqrt(rss / len(times))),
            "r_squared": 1 - rss / tss if tss > 0 else np.nan,
        })
        splines.append(spline)
    curves = np.column_stack([spline(reference_times) for spline in splines])
    location, scale = scaling_parameters(curves, scaling) if scale_override is None else scale_override
    return {"splines": splines, "scale": np.asarray(scale), "location": np.asarray(location),
            "reference_times": reference_times, "curves": curves, "records": records,
            "times_observed": times, "values_observed": values}


def derivatives(fit, times, order=1):
    return np.column_stack([
        spline.derivative(order)(times) / scale
        for spline, scale in zip(fit["splines"], fit["scale"])
    ])


def detector_profiles(fit, upper=175.0, exact=True, compute_curvature=True):
    times_observed = fit["times_observed"]
    if upper + ANGLE_OFFSET > times_observed[-1] + 1e-9:
        raise ValueError("Angle evaluation would extrapolate beyond observations")
    n_points = int(np.floor((upper - 35.0) / GRID_STEP + 1e-8)) + 1
    times = 35.0 + np.arange(n_points) * GRID_STEP
    times = times[(times >= 40.0) & (times <= upper + 1e-9)]
    if times[0] - ANGLE_OFFSET < times_observed[0]:
        raise ValueError("Angle evaluation precedes first observation")
    before = derivatives(fit, times - ANGLE_OFFSET)
    after = derivatives(fit, times + ANGLE_OFFSET)
    norm_before = np.linalg.norm(before, axis=1)
    norm_after = np.linalg.norm(after, axis=1)
    valid = (norm_before > LOW_SPEED) & (norm_after > LOW_SPEED)
    angle = np.full(len(times), np.nan)
    if exact:
        unit_before = before[valid] / norm_before[valid, None]
        unit_after = after[valid] / norm_after[valid, None]
        cosine = np.einsum("ij,ij->i", unit_before, unit_after)
    else:
        cosine = np.einsum("ij,ij->i", before[valid], after[valid]) / (
            norm_before[valid] * norm_after[valid] + EPSILON)
    angle[valid] = np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0)))
    velocity = derivatives(fit, times)
    speed = np.linalg.norm(velocity, axis=1)
    profiles = {"times": times, "angle": angle, "speed": speed,
                "velocity": velocity, "norm_before": norm_before, "norm_after": norm_after}
    if compute_curvature:
        acceleration = derivatives(fit, times, order=2)
        valid_curvature = speed > LOW_SPEED
        tangent = velocity[valid_curvature] / speed[valid_curvature, None]
        tangent_acceleration = np.einsum("ij,ij->i", acceleration[valid_curvature], tangent)
        normal_squared = (np.sum(acceleration[valid_curvature] ** 2, axis=1)
                          - tangent_acceleration ** 2)
        denominator = speed[valid_curvature] ** 2 + (0.0 if exact else EPSILON)
        curvature = np.full(len(times), np.nan)
        curvature[valid_curvature] = np.sqrt(np.maximum(normal_squared, 0.0)) / denominator
        profiles["curvature"] = curvature
    return profiles


def extract_transition(profile, times, search_range=(100.0, 175.0), exact=True):
    finite = np.isfinite(profile)
    profile_for_peaks = np.where(finite, profile, -np.inf)
    peaks, _ = find_peaks(profile_for_peaks, distance=50)
    lower, upper = search_range
    candidates = peaks[(times[peaks] >= lower) & (times[peaks] <= upper + 1e-9)]
    if not len(candidates):
        return None
    peak_index = int(candidates[np.argmax(profile_for_peaks[candidates])])
    peak_height = float(profile[peak_index])
    if peak_height <= 0:
        return None
    in_range = (times >= lower) & (times <= upper + 1e-9)
    above = finite & in_range & (profile >= .5 * peak_height)
    left = right = peak_index
    while left > 0 and above[left - 1]:
        left -= 1
    while right + 1 < len(times) and above[right + 1]:
        right += 1
    segment = np.arange(left, right + 1)
    range_indices = np.flatnonzero(in_range)
    prominence = float(peak_prominences(profile_for_peaks, [peak_index])[0][0])
    weights = profile[segment] + (0.0 if exact else EPSILON)
    return {"onset": float(times[left]), "peak": float(times[peak_index]),
            "centroid": float(np.average(times[segment], weights=weights)),
            "end": float(times[right]), "width": float(times[right] - times[left]),
            "peak_height": peak_height, "prominence": prominence,
            "left_limited": bool(left == range_indices[0]),
            "right_limited": bool(right == range_indices[-1]),
            "peak_index": peak_index, "segment_indices": segment,
            "candidate_peak_times": times[candidates].tolist(),
            "candidate_peak_heights": profile[candidates].tolist(),
            "threshold": .5 * peak_height}

