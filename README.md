# sugar-trajectory-toy

A small, fully synthetic example of the joint four-sugar trajectory workflow: curve fitting, range normalization, directional-angle profile, half-height W2 interval, and angle-weighted centroid.

**No orchard measurements, manuscript files, or empirical tree residuals are included.** All concentrations are arbitrary-unit values generated from invented curves. This package demonstrates the calculation and how to read its output. It does not reproduce the manuscript's simulations or detection rates, and it is not a validation of the method or a physiological result.

A Korean version of this guide is in [README_KO.md](README_KO.md). Calculation definitions are in [docs/method.md](docs/method.md) (Korean).

![Synthetic demonstration](docs/assets/demo_overview.png)

## Quick start

Python 3.11 or later.

```bash
python -m pip install -e .
sugar-trajectory demo --out outputs/demo --seed 42
python -m unittest discover -s tests -v
```

If the command is not found (common on Windows), use `python -m sugar_trajectory demo --out outputs/demo --seed 42`.

The demo generates six synthetic seasons × five replicates × eleven sampling days (30–180 DAFB, 15-day spacing). The default `sugar_like` scenario imitates a qualitative pattern: fructose, glucose and sorbitol rise early and level off, while sucrose stays low and accelerates late. Shapes and constants are invented, not fitted to data.

| Output file | Content |
| --- | --- |
| `synthetic_data.csv` | generated synthetic data |
| `transition_summary.csv` | resolved flag, onset, peak, centroid, end, width, boundary-limited flags |
| `fit_diagnostics.csv` | per-sugar fit diagnostics, including FITPACK internal knot count |
| `angle_profiles.csv` | directional-angle profiles |
| `fitted_curves.csv` | fitted and normalized curves on the evaluation grid |
| `demo_overview.png/.pdf/.svg` | six-panel figure |
| `run_manifest.json` | run settings and provenance |

For pinned library versions used for the numerical checks: `python -m pip install -r requirements-repro.txt` then `python -m pip install -e . --no-deps`.

## Calculation

1. Fit each sugar's concentration curve.
2. Min–max normalize each fitted curve over 35–175 DAFB.
3. Take the four-component velocity vector.
4. Compute the angle between unit velocity vectors approximately 2.10 d before and after each focal date.
5. Select an interior peak inside the W1 or W2 search range.
6. Extract the contiguous interval at or above 50% of the peak height and its angle-weighted centroid.

Detector profiles in this demo follow the supplementary diagnostic implementation (40–175 DAFB); the main annual-profile routine evaluates 35–175 DAFB. Both use 35–175 DAFB for normalization. Unresolved profiles stay unresolved; they are never replaced by a boundary value. Intervals touching a search limit are flagged (`*` in the figure).

## Two curve representations

| Setting | Computation | Note |
| --- | --- | --- |
| `fitpack` (reference) | cubic, `s = 0.5 · n · var(y, ddof=0)` | In the manuscript data this gave a global cubic (no internal knots). On new data, knots may be added, so check the reported knot count. |
| `natural` (comparison) | natural cubic smoothing spline, effective degrees of freedom 4 | Included to show how timing summaries depend on the curve representation. It is not a better or "correct" version, and EDF 4 is not the same curve as a four-coefficient polynomial. |

In the demo the two representations return different centroids for the same data. That difference is the point of showing both: a centroid is conditional on the curve representation and should be reported together with it. GCV is not included.

## Compare the three demo scenarios

Run the **Run scenarios** workflow (Actions tab), or locally:

```bash
sugar-trajectory demo --scenario sugar_like --out outputs/sugar_like --seed 42
sugar-trajectory demo --scenario transition --out outputs/transition --seed 42
sugar-trajectory demo --scenario constant_direction --noise 0 --out outputs/constant_direction --seed 42
python examples/compare_scenarios.py outputs --out outputs/compare_3scenarios.png
```

![Three-scenario comparison](docs/assets/compare_3scenarios.png)

The two methods' centroids differ by about 30 d (`sugar_like`) and about 10 d (`transition`). With no directional change (`constant_direction`) the angle is about 0° and the centroid is meaningless. Read the peak height together with the centroid. Synthetic data in arbitrary units; illustrative only, not a validation.

## Using your own CSV

```bash
sugar-trajectory analyze my_sugars.csv --out outputs/custom --methods fitpack natural
```

Default columns: `Season`, `Replicate`, `DAFB`, `Fructose`, `Glucose`, `Sorbitol`, `Sucrose`. Replicates within a season are averaged by sampling day before fitting. For pre-averaged rows use `--replicate-col none`. Use `--group-col`, `--time-col` and `--components` for other column names. The fixed evaluation range and ±comparison offset must lie inside the observed range; the 30–180 DAFB design satisfies this. Applying the defaults to another time scale does not carry the same biological meaning.

Python API:

```python
from sugar_trajectory import analyze, make_toy_data

sugars = ["Fructose", "Glucose", "Sorbitol", "Sucrose"]
data = make_toy_data(seed=42)
means = data.loc[data["Season"] == "Toy01"].groupby("DAFB", as_index=False)[sugars].mean()
result = analyze(means["DAFB"].to_numpy(), means[sugars].to_numpy(), method="fitpack", component_names=sugars)
print(result.summary_frame())
```

## Reading results

- A returned peak does not establish a physiological transition.
- The centroid is a computed summary within the specified fitting and detection rules.
- The reference (FITPACK) centroid is a representation-specific summary. For trajectories whose shape or timing differs from smooth logistic curves it may be displaced relative to the analytic directional feature, so report it together with the curve representation.
- Other scenarios are available: `--scenario transition` and `--scenario constant_direction` (a straight-line control).

## License and citation

MIT License (see `LICENSE`). Citation metadata is in `CITATION.cff`; no DOI has been assigned.
