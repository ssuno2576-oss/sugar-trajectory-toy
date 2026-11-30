"""Run from any directory after installing the package with pip install -e ."""

from pathlib import Path
import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from sugar_trajectory import analyze_groups
from sugar_trajectory.toy import make_toy_data
from sugar_trajectory.plotting import plot_demo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("toy_output"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--noise", type=float, default=0.02)
    parser.add_argument("--scenario", choices=["sugar_like", "transition", "constant_direction"], default="sugar_like")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    data = make_toy_data(seed=args.seed, noise=args.noise, scenario=args.scenario)
    data.to_csv(args.output / "synthetic_data.csv", index=False)
    (args.output / "synthetic_metadata.json").write_text(
        json.dumps(data.attrs, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    results = analyze_groups(data)
    rows = []
    for (season, method), result in results.items():
        table = result.summary_frame().copy()
        table.insert(0, "Season", season)
        if "method" not in table.columns:
            table.insert(1, "method", method)
        rows.append(table)
    pd.concat(rows, ignore_index=True).to_csv(args.output / "transition_summary.csv", index=False)
    fig, axes, artists = plot_demo(data, results)
    for extension in ("png", "pdf", "svg"):
        fig.savefig(args.output / f"synthetic_demo.{extension}", dpi=180)
    plt.close(fig)
    print(f"Synthetic demonstration written to: {args.output.resolve()}")
    print("All concentrations are arbitrary-unit synthetic values.")


if __name__ == "__main__":
    main()
