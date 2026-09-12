from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t, ttest_rel, wilcoxon


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "research"
    / "results"
    / "baseline_comparison.csv"
)


METRICS = [
    "average_waiting_time_s",
    "average_travel_time_s",
    "maximum_queue_vehicles",
    "average_speed_mps",
    "throughput_vph",
    "total_stops",
    "average_stops_per_completed_vehicle",
]


def main():
    df = pd.read_csv(INPUT_FILE)

    fixed = (
        df[df["controller"] == "fixed_time"]
        .sort_values(["scenario", "seed"])
        .reset_index(drop=True)
    )

    adaptive = (
        df[df["controller"] == "rule_based_adaptive"]
        .sort_values(["scenario", "seed"])
        .reset_index(drop=True)
    )

    if len(fixed) != len(adaptive):
        raise ValueError("Controller groups do not have equal numbers of runs.")

    print()
    print("=" * 110)
    print("FlowSync AI - Paired Statistical Analysis")
    print("=" * 110)
    print(f"Paired observations: {len(fixed)}")
    print()

    print(
        f"{'Metric':42}"
        f"{'Mean Diff':>12}"
        f"{'95% CI Low':>13}"
        f"{'95% CI High':>14}"
        f"{'t-test p':>12}"
        f"{'Wilcoxon p':>14}"
    )

    print("-" * 110)

    for metric in METRICS:
        fixed_values = fixed[metric].to_numpy(dtype=float)
        adaptive_values = adaptive[metric].to_numpy(dtype=float)

        # Positive difference means adaptive > fixed.
        differences = adaptive_values - fixed_values

        mean_difference = np.mean(differences)
        sd_difference = np.std(differences, ddof=1)
        n = len(differences)

        standard_error = sd_difference / np.sqrt(n)

        t_critical = t.ppf(0.975, df=n - 1)

        ci_low = mean_difference - t_critical * standard_error
        ci_high = mean_difference + t_critical * standard_error

        t_result = ttest_rel(
            fixed_values,
            adaptive_values,
        )

        wilcoxon_result = wilcoxon(
            fixed_values,
            adaptive_values,
        )

        print(
            f"{metric:42}"
            f"{mean_difference:12.3f}"
            f"{ci_low:13.3f}"
            f"{ci_high:14.3f}"
            f"{t_result.pvalue:12.6f}"
            f"{wilcoxon_result.pvalue:14.6f}"
        )

    print()
    print("=" * 110)
    print("Scenario-level waiting-time comparison")
    print("=" * 110)
    print()

    scenario_summary = (
        df.groupby(["scenario", "controller"])["average_waiting_time_s"]
        .agg(["mean", "std"])
        .round(3)
    )

    print(scenario_summary.to_string())

    print()
    print("=" * 110)
    print("Percentage change: Rule-based adaptive vs Fixed-time")
    print("=" * 110)
    print()

    for metric in METRICS:
        fixed_mean = fixed[metric].mean()
        adaptive_mean = adaptive[metric].mean()

        if fixed_mean == 0:
            change = np.nan
        else:
            change = (
                (adaptive_mean - fixed_mean)
                / fixed_mean
                * 100
            )

        print(
            f"{metric:42}: "
            f"{change:+.2f}%"
        )

    print()


if __name__ == "__main__":
    main()