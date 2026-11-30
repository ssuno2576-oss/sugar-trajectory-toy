"""Command-line entry points for synthetic and user-supplied trajectories."""

import argparse
from pathlib import Path
import sys

import pandas as pd

from . import __version__, analyze_groups
from .core import SUGARS
from .reporting import export_results


def _parser():
    parser = argparse.ArgumentParser(
        prog="sugar-trajectory",
        description="Run the fixed reference trajectory calculation on synthetic or supplied data.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="Generate synthetic data and run both reference fits")
    demo.add_argument("--out", type=Path, default=Path("outputs/demo"))
    demo.add_argument("--seed", type=int, default=42)
    demo.add_argument("--noise", type=float, default=0.02)
    demo.add_argument("--seasons", type=int, default=6)
    demo.add_argument("--replicates", type=int, default=5)
    demo.add_argument("--scenario", choices=["sugar_like", "transition", "constant_direction"], default="sugar_like")
    demo.add_argument("--no-plot", action="store_true")
    custom = sub.add_parser("analyze", help="Analyze a wide CSV; identifiers and values are configurable")
    custom.add_argument("input", type=Path)
    custom.add_argument("--out", type=Path, default=Path("outputs/custom"))
    custom.add_argument("--methods", nargs="+", choices=["fitpack", "natural"], default=["fitpack", "natural"])
    custom.add_argument("--group-col", default="Season")
    custom.add_argument("--replicate-col", default="Replicate", help="Use 'none' for pre-averaged rows")
    custom.add_argument("--time-col", default="DAFB")
    custom.add_argument("--components", nargs="+", default=list(SUGARS))
    custom.add_argument("--no-plot", action="store_true")
    return parser


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            from .toy import make_toy_data
            parameters = dict(seed=args.seed, n_seasons=args.seasons,
                              n_replicates=args.replicates, noise=args.noise,
                              scenario=args.scenario)
            data = make_toy_data(**parameters)
            results = analyze_groups(data)
            summary = export_results(results, args.out, data=data, synthetic=True,
                                     seed=args.seed, toy_parameters=parameters,
                                     make_plot=not args.no_plot)
        else:
            data = pd.read_csv(args.input)
            replicate_col = None if args.replicate_col.lower() == "none" else args.replicate_col
            results = analyze_groups(
                data, group_col=args.group_col, replicate_col=replicate_col,
                time_col=args.time_col, component_cols=args.components, methods=args.methods,
            )
            # The convenience plot has four component panels; arbitrary N-D
            # inputs retain their complete analysis in the exported tables.
            plot_data = None
            if not args.no_plot and len(args.components) == 4:
                rename = {args.group_col: "Season", args.time_col: "DAFB"}
                if replicate_col:
                    rename[replicate_col] = "Replicate"
                plot_data = data.rename(columns=rename)
            summary = export_results(results, args.out, data=plot_data, input_path=args.input,
                                     synthetic=False, make_plot=plot_data is not None)
        w2 = summary.loc[(summary.detector == "angle") & (summary.window == "W2"),
                         ["Season", "method", "fit_form", "resolved", "onset", "centroid", "end",
                          "left_limited", "right_limited"]]
        print(w2.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
        print(f"\nSaved results to {args.out.resolve()}")
        if args.command == "demo":
            print("Synthetic demonstration only; these are not manuscript measurements or validation rates.")
        return 0
    except (ValueError, OSError) as error:
        parser.exit(2, f"sugar-trajectory: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
