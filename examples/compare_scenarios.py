"""Compare the three demo scenarios in one figure (synthetic data only).

Usage (after running the three demos into outputs/<scenario>/):
    python examples/compare_scenarios.py outputs --out outputs/compare_3scenarios.png

Rows: sucrose fit, angle curve (own scale), angle curve (common 0-10 deg scale),
W2 centroids over the six synthetic seasons. Illustrative only; not a validation.
Font: Times New Roman if installed, else Liberation Serif, else DejaVu Serif.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager as fm

PRIMARY, EDF4 = "#2166a5", "#c9692b"
SCENARIOS = [
    ("sugar_like", "sugar_like (late sucrose rise)"),
    ("transition", "transition (weak bend)"),
    ("constant_direction", "constant_direction (no change)"),
]


def _set_font() -> str:
    installed = {f.name for f in fm.fontManager.ttflist}
    for name in ("Times New Roman", "Liberation Serif", "DejaVu Serif"):
        if name in installed:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["pdf.fonttype"] = 42
    return plt.rcParams["font.family"][0]


def make_figure(outputs: Path, out: Path) -> Path:
    _set_font()
    fig, ax = plt.subplots(4, 3, figsize=(15, 15), dpi=130)
    for j, (scen, title) in enumerate(SCENARIOS):
        d = outputs / scen
        syn = pd.read_csv(d / "synthetic_data.csv")
        fit = pd.read_csv(d / "fitted_curves.csv")
        ang = pd.read_csv(d / "angle_profiles.csv")
        ts = pd.read_csv(d / "transition_summary.csv")
        ts = ts[(ts.detector == "angle") & (ts.window == "W2")]
        fig.text([0.19, 0.51, 0.84][j], 0.985, title, fontsize=15,
                 fontweight="bold", ha="center")
        s1 = syn[syn.Season == "Toy01"].groupby("DAFB").Sucrose.mean()
        a = ax[0, j]
        a.plot(s1.index, s1.values, "o", color="#333", ms=5)
        for me, c, ls in (("fitpack", PRIMARY, "-"), ("natural", EDF4, "--")):
            f = fit[(fit.Season == "Toy01") & (fit.method == me) & (fit.component == "Sucrose")]
            a.plot(f.DAFB, f.fitted_value, ls, color=c, lw=2)
        a.axhline(0, color="gray", lw=0.6)
        a.set_ylabel("Sucrose (a.u.)")
        a1, a2 = ax[1, j], ax[2, j]
        for me, c, ls in (("fitpack", PRIMARY, "-"), ("natural", EDF4, "--")):
            p = ang[(ang.Season == "Toy01") & (ang.method == me) & (ang.DAFB >= 100)]
            if scen == "constant_direction":
                a1.plot(p.DAFB, p.angle_deg, "-", color=c, lw=0.5, alpha=0.45)
            else:
                a1.plot(p.DAFB, p.angle_deg, ls, color=c, lw=2)
                a2.plot(p.DAFB, p.angle_deg, ls, color=c, lw=2)
            r = ts[(ts.Season == "Toy01") & (ts.method == me)].iloc[0]
            a1.axvline(r.centroid, color=c, ls=":", lw=1.5)
        mx = ang[(ang.Season == "Toy01") & (ang.DAFB >= 100)].angle_deg.max()
        note = " (numerical noise)" if scen == "constant_direction" else ""
        a1.text(0.03, 0.93, f"max angle = {mx:.4g}°{note}", transform=a1.transAxes,
                fontsize=11, va="top")
        a1.set_xlim(100, 175); a1.set_ylabel("Directional angle (deg)")
        a2.set_xlim(100, 175); a2.set_ylim(0, 10)
        a2.set_ylabel("Angle, common y-axis 0–10°")
        if scen == "constant_direction":
            a2.plot([100, 175], [0, 0], color="#555", lw=1)
            a2.text(0.5, 0.5, f"≈ 0°\n(max {mx:.2g}°)\nno directional change",
                    transform=a2.transAxes, ha="center", va="center",
                    fontsize=13, color="#555")
        a = ax[3, j]
        for me, c, mk, ls in (("fitpack", PRIMARY, "o", "-"), ("natural", EDF4, "s", "--")):
            v = ts[ts.method == me].centroid.values
            a.plot(range(len(v)), v, mk + ls, color=c, lw=1.5)
        a.set_ylim(100, 175)
        a.set_xticks(range(6))
        a.set_xticklabels([f"Toy0{i}" for i in range(1, 7)], rotation=25)
        a.set_ylabel("W2 centroid (DAFB)")
        if scen == "constant_direction":
            a.text(0.5, 0.92, "noise: centroid meaningless", transform=a.transAxes,
                   ha="center", fontsize=11)
        else:
            gap = (ts[ts.method == "fitpack"].centroid.mean()
                   - ts[ts.method == "natural"].centroid.mean())
            a.text(0.5, 0.06, f"mean gap ≈ {gap:.0f} d", transform=a.transAxes,
                   ha="center", fontsize=11)
    for a in ax.ravel():
        a.tick_params(direction="in")
    for i, lab in enumerate(["(1) Sucrose curve (Toy01)", "(2) Angle curve (own scale)",
                             "(3) Angle curve (same 0–10° scale)", "(4) Centroid, 6 seasons"]):
        ax[i, 0].text(0, 1.02, lab, transform=ax[i, 0].transAxes, fontsize=13,
                      fontweight="bold", va="bottom")
    fig.text(0.5, 0.005, "blue solid: FITPACK primary   orange dashed: natural spline "
             "EDF 4   dotted: centroid. Illustrative synthetic data; not a validation.",
             ha="center", fontsize=10)
    plt.tight_layout(rect=[0, 0.02, 1, 0.97])
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("outputs", type=Path, help="folder holding the three scenario outputs")
    p.add_argument("--out", type=Path, default=Path("compare_3scenarios.png"))
    args = p.parse_args()
    print("saved", make_figure(args.outputs, args.out))


if __name__ == "__main__":
    main()
