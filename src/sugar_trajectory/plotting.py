"""Editable Matplotlib figures for the synthetic demonstration.

No font files or manuscript images are bundled. DejaVu Serif is supplied by
Matplotlib. Each function returns the figure, axes, and named artists.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

METHOD_COLORS = {"fitpack": "#24659B", "natural": "#C96B28"}
METHOD_LABELS = {"fitpack": "FITPACK reference", "natural": "Natural spline EDF 4"}
PLOT_STYLE = {
    "font.family": "DejaVu Serif", "font.size": 10,
    "axes.labelsize": 12, "axes.titlesize": 12,
    "xtick.labelsize": 10, "ytick.labelsize": 10,
    "legend.fontsize": 9, "axes.linewidth": 0.8,
    "xtick.direction": "in", "ytick.direction": "in",
    "xtick.top": True, "ytick.right": True,
    "svg.fonttype": "none", "pdf.fonttype": 42,
}


def _result_methods(results: Mapping, season: object) -> list[str]:
    return [method for method in ("fitpack", "natural") if (season, method) in results]


def plot_demo(
    data: pd.DataFrame,
    results: Mapping,
    season: object | None = None,
    *,
    synthetic: bool = True,
) -> tuple:
    """Plot four component curves, W2 angles, and synthetic-season centroids.

    ``results`` is the mapping returned by ``analyze_groups`` with the default
    column names. No calculation is performed again. Missing W2 estimates are
    left missing; no centroid is substituted at a search boundary.

    Returns ``(fig, axes, artists)``. Axis keys are ``A`` through ``F``. Artist
    names such as ``E_centroid_fitpack``, ``E_label_natural``, and ``legend``
    permit later edits without reconstructing a screenshot. Pass
    ``synthetic=False`` for user-supplied input: plot labels then describe input
    units and supplied groups, without claiming that the data are synthetic.
    """
    required = {"Season", "DAFB"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Missing plotting columns: {sorted(missing)}")
    seasons = list(pd.unique(data["Season"]))
    if not seasons:
        raise ValueError("Cannot plot an empty dataset")
    if season is None:
        season = seasons[0]
    if season not in seasons:
        raise ValueError(f"Unknown season: {season!r}")
    methods = _result_methods(results, season)
    if not methods:
        raise ValueError("No analyses were supplied for the selected season")
    component_names = tuple(results[(season, methods[0])].component_names)
    if len(component_names) != 4:
        raise ValueError("This six-panel plotting helper requires exactly four components")
    if any(tuple(results[(season, method)].component_names) != component_names for method in methods):
        raise ValueError("The plotted analyses must have the same component order")
    missing = set(component_names).difference(data.columns)
    if missing:
        raise ValueError(f"Missing plotting components: {sorted(missing)}")
    selected = data.loc[data["Season"] == season]
    grouped = selected.groupby("DAFB", sort=True)
    means = grouped[list(component_names)].mean()
    has_replicates = bool((grouped.size() > 1).all())
    deviations = grouped[list(component_names)].std(ddof=1).fillna(0.0)
    observed_times = means.index.to_numpy(dtype=float)
    display_times = np.linspace(observed_times.min(), observed_times.max(), 600)
    artists = {}
    with plt.rc_context(PLOT_STYLE):
        fig, array = plt.subplots(3, 2, figsize=(10.4, 10.1), squeeze=False)
        fig.subplots_adjust(left=0.10, right=0.98, bottom=0.165, top=0.925,
                            wspace=0.28, hspace=0.43)
        axes = dict(zip("ABCDEF", array.flat))
        title = "Synthetic data — four-component trajectory" if synthetic else "User-supplied trajectories"
        artists["title"] = fig.suptitle(f"{title} ({season})", fontsize=14, y=0.975)
        for column, (panel, name) in enumerate(zip("ABCD", component_names)):
            ax = axes[panel]
            artists[f"{panel}_observed"] = ax.errorbar(
                observed_times, means[name], yerr=deviations[name], fmt="o",
                color="#303A42", ecolor="#7C858D", markersize=3.7,
                elinewidth=0.8, capsize=2.0, zorder=4,
            )
            for method in methods:
                result = results[(season, method)]
                spline = result.fit["splines"][column]
                artists[f"{panel}_fit_{method}"], = ax.plot(
                    display_times, spline(display_times), color=METHOD_COLORS[method],
                    linestyle="-" if method == "fitpack" else "--", linewidth=1.6,
                )
            ax.set_title(f"({panel}) {name}", loc="left", fontweight="bold")
            ax.set_xlabel("DAFB", labelpad=3)
            ax.set_ylabel("Concentration (a.u.)" if synthetic else "Concentration (input units)", labelpad=3)
            ax.set_xlim(observed_times.min() - 2, observed_times.max() + 2)
            ax.set_xticks([30, 60, 90, 120, 150, 180])

        ax = axes["E"]
        maximum_angle = 0.0
        for index, method in enumerate(methods):
            result = results[(season, method)]
            times = result.profiles["times"]
            angle = result.profiles["angle"]
            color = METHOD_COLORS[method]
            artists[f"E_curve_{method}"], = ax.plot(
                times, angle, color=color, linewidth=1.6,
                linestyle="-" if method == "fitpack" else "--",
            )
            visible = (times >= 100) & np.isfinite(angle)
            if visible.any():
                maximum_angle = max(maximum_angle, float(np.max(angle[visible])))
            transition = result.results["angle_W2"]
            label = f"{METHOD_LABELS[method]}: unresolved"
            if transition is not None:
                artists[f"E_interval_{method}"] = ax.axvspan(
                    transition["onset"], transition["end"], color=color, alpha=0.08
                )
                artists[f"E_centroid_{method}"] = ax.axvline(
                    transition["centroid"], color=color, linestyle=":", linewidth=1.2
                )
                artists[f"E_peak_{method}"], = ax.plot(
                    transition["peak"], transition["peak_height"], marker="^",
                    color=color, linestyle="none", markersize=5,
                )
                flag = " *" if transition["left_limited"] or transition["right_limited"] else ""
                label = f"{METHOD_LABELS[method]}: {transition['centroid']:.1f} DAFB{flag}"
            artists[f"E_label_{method}"] = ax.text(
                0.03, 0.97 - 0.09 * index, label, transform=ax.transAxes,
                color=color, fontsize=8.5, va="top",
            )
        ax.set_title("(E) Directional feature and W2 centroid", loc="left", fontweight="bold")
        ax.set_xlabel("DAFB", labelpad=3)
        ax.set_ylabel("Directional angle (°)", labelpad=3)
        ax.set_xlim(100, 175)
        # This is only a display scale, never an extra detection threshold.
        ax.set_ylim(0, max(0.001, maximum_angle * 1.35))
        ax.set_xticks([100, 125, 150, 175])

        ax = axes["F"]
        x = np.arange(len(seasons))
        for method, marker in (("fitpack", "o"), ("natural", "s")):
            centroid = []
            for item in seasons:
                result = results.get((item, method))
                transition = None if result is None else result.results["angle_W2"]
                centroid.append(np.nan if transition is None else transition["centroid"])
            if np.isfinite(centroid).any():
                artists[f"F_centroids_{method}"], = ax.plot(
                    x, centroid, marker=marker, color=METHOD_COLORS[method],
                    linestyle="-" if method == "fitpack" else "--", linewidth=1.1,
                    markersize=4.7,
                )
        ax.set_title("(F) Synthetic-season W2 centroids" if synthetic else "(F) Group W2 centroids",
                     loc="left", fontweight="bold")
        ax.set_xticks(x, [str(item) for item in seasons], rotation=25)
        ax.set_xlabel("Synthetic season" if synthetic else "Group", labelpad=3)
        ax.set_ylabel("Centroid (DAFB)", labelpad=3)
        ax.set_ylim(100, 175)

        observed_label = "Synthetic mean" if synthetic else "Observed mean"
        if has_replicates:
            observed_label += " ± replicate SD"
        handles = [Line2D([], [], marker="o", linestyle="none", color="#303A42",
                          markersize=4, label=observed_label)]
        for method in ("fitpack", "natural"):
            if any(key[1] == method for key in results):
                handles.append(Line2D([], [], color=METHOD_COLORS[method],
                                      linestyle="-" if method == "fitpack" else "--",
                                      linewidth=1.6, label=METHOD_LABELS[method]))
        artists["legend"] = fig.legend(
            handles=handles, loc="upper center", bbox_to_anchor=(0.54, 0.072),
            ncol=len(handles), frameon=False, handlelength=2.0,
            columnspacing=1.5, handletextpad=0.5, borderaxespad=0,
        )
        artists["note"] = fig.text(
            0.54, 0.012,
            "Shading: half-height W2 interval; dotted line: centroid. * Search-limited interval.\n"
            + ("Illustrative synthetic data in arbitrary units; not a physiological validation." if synthetic
               else "Timing summaries are conditional on the fitting and detection rules."),
            ha="center", va="bottom", fontsize=8,
        )
        for item in axes.values():
            for spine in item.spines.values():
                spine.set_visible(True)
            item.tick_params(which="both", top=True, right=True, pad=3)
    return fig, axes, artists
