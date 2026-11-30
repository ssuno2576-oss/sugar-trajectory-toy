"""Synthetic examples for learning the trajectory workflow.

The parameters below are illustrative constants. No study observations,
empirical tree deviations, fitted study parameters, or weather data are used.
Concentrations have arbitrary units; these are not simulated HPLC measurements.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.special import expit


SUGARS = ("Fructose", "Glucose", "Sorbitol", "Sucrose")
TOY_TIMES = np.arange(30.0, 181.0, 15.0)
_BASELINE = np.array([8.0, 4.0, 12.0, 2.0])
_AMPLITUDE = np.array([220.0, 95.0, 150.0, 100.0])
_SLOPE_CHANGES = np.array([-0.70, -0.55, -0.35, 1.65])
SCENARIOS = ("sugar_like", "transition", "constant_direction")
# Season-to-season displacement of the late sucrose rise in the ``sugar_like``
# scenario. These are arbitrary illustrative offsets, not estimates from data.
_SUGAR_LIKE_OFFSETS = np.array([-4.0, 2.0, -1.0, 5.0, -2.0, 3.0])


def _logistic_progress(times: np.ndarray, center: float, width: float) -> np.ndarray:
    """Logistic cumulative curve rescaled to 0 at 30 and 1 at 180."""
    start = expit((30.0 - center) / width)
    stop = expit((180.0 - center) / width)
    return (expit((times - center) / width) - start) / (stop - start)


def _positive_integer(value: int, name: str) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be a positive integer")
    if value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(value)


def mean_progress(
    times: np.ndarray,
    *,
    center: float = 150.0,
    width: float = 6.0,
    scenario: str = "transition",
) -> np.ndarray:
    """Return the four synthetic mean progress curves over 30–180 time units.

    ``sugar_like`` gives a qualitative four-sugar pattern: fructose, glucose and
    sorbitol rise early with the largest 15-unit increments near 90–105 and then
    level off, while sucrose stays low and accelerates late (largest increment
    near 135–150). ``center`` is the late sucrose-rise midpoint and ``width`` its
    logistic scale. The shapes are invented for illustration, not fitted to data.

    ``transition`` integrates slopes ``1 + c_j * logistic((t-center)/width)``
    and rescales each integral to zero at 30 and one at 180. The switch
    parameter ``center`` is not a trajectory centroid.

    ``constant_direction`` gives all components the same logistic progress.
    After componentwise range normalization, its expected direction is constant.
    Noise added by :func:`make_toy_data` can change the fitted direction.
    """
    times = np.asarray(times, dtype=float)
    if times.ndim != 1 or not np.isfinite(times).all():
        raise ValueError("times must be a finite one-dimensional array")
    if not np.isfinite(center) or not np.isfinite(width) or width <= 0:
        raise ValueError("center must be finite and width must be positive")
    if scenario not in SCENARIOS:
        raise ValueError(f"scenario must be one of {SCENARIOS}")

    if scenario == "sugar_like":
        hexose_center = 100.0 + 0.5 * (center - 145.0)
        fructose = _logistic_progress(times, hexose_center, 22.0)
        glucose = _logistic_progress(times, hexose_center, 24.0)
        sorbitol = _logistic_progress(times, hexose_center - 3.0, 28.0)
        sucrose = (0.10 * _logistic_progress(times, 60.0, 30.0)
                   + 0.90 * _logistic_progress(times, center, width))
        return np.column_stack([fructose, glucose, sorbitol, sucrose])

    if scenario == "constant_direction":
        # A shared nonlinear time course traces a straight line in sugar space.
        start = expit((30.0 - center) / width)
        stop = expit((180.0 - center) / width)
        if stop - start <= np.finfo(float).eps:
            raise ValueError("The chosen center/width gives a degenerate progress range")
        common = (expit((times - center) / width) - start) / (stop - start)
        return np.repeat(common[:, None], len(SUGARS), axis=1)

    initial_softplus = np.logaddexp(0.0, (30.0 - center) / width)
    integrated = (times[:, None] - 30.0) + _SLOPE_CHANGES * width * (
        np.logaddexp(0.0, (times[:, None] - center) / width) - initial_softplus
    )
    final_integral = 150.0 + _SLOPE_CHANGES * width * (
        np.logaddexp(0.0, (180.0 - center) / width) - initial_softplus
    )
    return integrated / final_integral


def make_toy_data(
    seed: int = 42,
    n_seasons: int = 6,
    n_replicates: int = 5,
    noise: float = 0.02,
    scenario: str = "sugar_like",
) -> pd.DataFrame:
    """Generate a balanced, entirely synthetic four-component panel.

    Parameters
    ----------
    seed
        NumPy random-generator seed. Identical arguments produce identical rows
        in the same NumPy environment.
    n_seasons, n_replicates
        Numbers of synthetic seasons and independently generated replicates.
        Replicate numbers are labels, not study tree identities.
    noise
        Non-negative log-scale noise multiplier. Zero returns the exact mean
        curves. The noise is generated independently for each season and
        replicate; no empirical residual resampling is performed.
    scenario
        ``sugar_like`` (default), ``transition`` or ``constant_direction``.

    Returns
    -------
    pandas.DataFrame
        Columns ``Season``, ``Replicate``, ``DAFB`` and four sugar names.
        Default shape is 330 rows × 7 columns. Concentrations are arbitrary units.

    Notes
    -----
    This one-dataset demonstration does not reproduce the manuscript's
    conditional simulation detection rates, bias, or RMSE. The synthetic noise
    structure differs from the empirical tree-block simulation in that analysis.
    """
    n_seasons = _positive_integer(n_seasons, "n_seasons")
    n_replicates = _positive_integer(n_replicates, "n_replicates")
    if not np.isscalar(noise) or not np.isfinite(noise) or noise < 0:
        raise ValueError("noise must be a finite non-negative scalar")
    if scenario not in SCENARIOS:
        raise ValueError(f"scenario must be one of {SCENARIOS}")
    rng = np.random.default_rng(seed)
    # These parameter sequences are constructed here, not estimated from data.
    centers = 150.0 + (np.linspace(-5.0, 5.0, n_seasons) if n_seasons > 1 else np.zeros(1))
    mean_parameters = []
    records = []
    rho = 0.65
    for index, center in enumerate(centers):
        season = f"Toy{index + 1:02d}"
        if scenario == "constant_direction":
            actual_center = 112.0 + 0.3 * (center - 150.0)
            width = 25.0
        elif scenario == "sugar_like":
            actual_center = 145.0 + float(_SUGAR_LIKE_OFFSETS[index % len(_SUGAR_LIKE_OFFSETS)])
            width = 12.0
        else:
            actual_center = float(center)
            width = 6.0
        progress = mean_progress(
            TOY_TIMES, center=actual_center, width=width, scenario=scenario
        )
        # Small deterministic scale differences illustrate component normalization.
        scale_factor = 1.0 + 0.015 * (index - (n_seasons - 1) / 2.0)
        if scale_factor <= 0:
            raise ValueError("Too many seasons for this illustrative scale sequence")
        mean = _BASELINE + scale_factor * _AMPLITUDE * progress
        mean_parameters.append(
            {"season": season, "progress_center": actual_center, "width": width,
             "amplitude_multiplier": scale_factor}
        )
        for replicate in range(1, n_replicates + 1):
            intercept = rng.normal(size=len(SUGARS))
            innovations = rng.normal(size=(len(TOY_TIMES), len(SUGARS)))
            ar = np.empty_like(innovations)
            ar[0] = innovations[0]
            for row in range(1, len(TOY_TIMES)):
                ar[row] = rho * ar[row - 1] + np.sqrt(1.0 - rho**2) * innovations[row]
            # Correct the lognormal mean; positivity does not require clipping.
            sigma = float(noise)
            log_factor = sigma * (0.5 * intercept + ar) - 0.5 * sigma**2 * 1.25
            observed = mean * np.exp(log_factor)
            for row, day in enumerate(TOY_TIMES):
                records.append(
                    {"Season": season, "Replicate": replicate, "DAFB": float(day),
                     **{name: float(observed[row, col]) for col, name in enumerate(SUGARS)}}
                )
    frame = pd.DataFrame.from_records(records)
    frame.attrs.update(
        data_kind="synthetic", concentration_units="arbitrary units",
        scenario=scenario, seed=int(seed), noise=float(noise),
        n_seasons=n_seasons, n_replicates=n_replicates,
        generator="qualitative four-sugar logistic pattern, integrated-logistic-slope, or shared-logistic progress",
        source="invented constants and synthetic Gaussian innovations; no study data",
        mean_parameters=mean_parameters,
    )
    return frame
