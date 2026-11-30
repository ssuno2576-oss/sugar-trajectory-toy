"""Export auditable tables, figures and a run manifest."""

from pathlib import Path
from typing import Any
import hashlib
import json
import platform

import matplotlib
import numpy as np
import pandas as pd
import scipy

from .api import reference_settings


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, np.ndarray):
        return _json_safe(value.tolist())
    if isinstance(value, np.generic):
        return _json_safe(value.item())
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def export_results(
    results, out, *, data=None, synthetic=False, seed=None,
    input_path=None, toy_parameters=None, make_plot=True,
):
    """Write fixed-schema CSVs and strict JSON without serializing splines.

    The input observations are written only when ``synthetic=True``. Custom
    inputs are referenced by basename and hash, not copied into the output.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    summaries, diagnostics, profiles, curves = [], [], [], []
    methods = []
    group_labels = []
    for (group, method), result in results.items():
        if method not in methods:
            methods.append(method)
        if group not in group_labels:
            group_labels.append(group)
        summary = result.summary_frame()
        summary.insert(0, "Season", group)
        summaries.append(summary)
        fit = result.fit_diagnostics_frame()
        fit.insert(0, "Season", group)
        # Lists are encoded as JSON, so CSV consumers can parse knot locations.
        fit["knot_locations"] = fit["knot_locations"].map(json.dumps)
        diagnostics.append(fit)
        profile = pd.DataFrame({
            "Season": group, "method": method, "DAFB": result.profiles["times"],
            "angle_deg": result.profiles["angle"],
            "speed": result.profiles["speed"],
        })
        if "curvature" in result.profiles:
            profile["curvature"] = result.profiles["curvature"]
        profiles.append(profile)
        for index, component in enumerate(result.component_names):
            curves.append(pd.DataFrame({
                "Season": group, "method": method, "component": component,
                "DAFB": result.fit["reference_times"],
                "fitted_value": result.fit["curves"][:, index],
                "normalized_value": (result.fit["curves"][:, index]
                                     - result.fit["location"][index]) / result.fit["scale"][index],
            }))
    if not summaries:
        raise ValueError("No analysis results were provided")
    tables = {
        "transition_summary.csv": pd.concat(summaries, ignore_index=True),
        "fit_diagnostics.csv": pd.concat(diagnostics, ignore_index=True),
        "angle_profiles.csv": pd.concat(profiles, ignore_index=True),
        "fitted_curves.csv": pd.concat(curves, ignore_index=True),
    }
    if synthetic and data is not None:
        tables["synthetic_data.csv"] = data
    for filename, frame in tables.items():
        frame.to_csv(out / filename, index=False, float_format="%.15g")
    plot_files = []
    if make_plot and data is not None:
        from .plotting import plot_demo
        import matplotlib.pyplot as plt
        fig, _, _ = plot_demo(data, results, synthetic=synthetic)
        stem = "demo_overview" if synthetic else "analysis_overview"
        for extension in ("png", "pdf", "svg"):
            path = out / f"{stem}.{extension}"
            fig.savefig(path, dpi=200, facecolor="white")
            plot_files.append(path.name)
        plt.close(fig)
    from . import __version__
    manifest = {
        "package": "sugar-trajectory-toy", "version": __version__,
        "data_origin": "fully synthetic" if synthetic else "user supplied",
        "purpose": "synthetic demonstration" if synthetic else "analysis of supplied data",
        "full_manuscript_reproduction_claimed": False,
        "seed": seed if synthetic else None,
        "toy_parameters": toy_parameters if synthetic else None,
        "input_basename": Path(input_path).name if input_path else None,
        "input_sha256": hashlib.sha256(Path(input_path).read_bytes()).hexdigest() if input_path else None,
        "groups": group_labels, "methods": methods,
        "settings": reference_settings(),
        "runtime": {
            "python": platform.python_version(), "numpy": np.__version__,
            "scipy": scipy.__version__, "pandas": pd.__version__,
            "matplotlib": matplotlib.__version__,
        },
        "interpretation": [
            "A resolved interval requires an internal selected peak; its edges may be boundary-limited.",
            "Very small numerical peaks are not removed by an automatic amplitude screen.",
            "Centroids summarize the fitted trajectory and are not validated physiological or harvest dates.",
            "FITPACK results are global cubics only when all component internal-knot counts are zero.",
            "A toy run does not estimate the manuscript's simulation detection rates.",
        ],
        "files": {},
    }
    for name in [*tables, *plot_files]:
        content = (out / name).read_bytes()
        manifest["files"][name] = {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
    (out / "run_manifest.json").write_text(
        json.dumps(_json_safe(manifest), ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return tables["transition_summary.csv"]
