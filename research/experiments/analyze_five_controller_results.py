from pathlib import Path
import itertools

import numpy as np
import pandas as pd
from scipy.stats import (
    friedmanchisquare,
    wilcoxon,
    t,
)


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "research"
    / "results"
    / "five_controller_comparison.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "research"
    / "results"
)


# ============================================================
# EXPERIMENT DEFINITION
# ============================================================

CONTROLLERS = [
    "fixed_time",
    "rule_based_adaptive",
    "decision_tree",
    "random_forest",
    "xgboost",
]

METRICS = [
    "completion_rate",
    "avg_waiting_time",
    "avg_travel_time",
    "max_queue",
    "avg_speed",
    "throughput",
    "total_stops",
    "stops_per_completed_vehicle",
]

LOWER_IS_BETTER = {
    "completion_rate": False,
    "avg_waiting_time": True,
    "avg_travel_time": True,
    "max_queue": True,
    "avg_speed": False,
    "throughput": False,
    "total_stops": True,
    "stops_per_completed_vehicle": True,
}


# ============================================================
# HELPERS
# ============================================================

def confidence_interval_95(values):
    values = np.asarray(values, dtype=float)
    values = values[~np.isnan(values)]

    n = len(values)

    if n == 0:
        return np.nan, np.nan, np.nan, np.nan

    mean = np.mean(values)

    if n == 1:
        return mean, np.nan, np.nan, np.nan

    sd = np.std(values, ddof=1)

    critical = t.ppf(0.975, df=n - 1)
    margin = critical * sd / np.sqrt(n)

    return mean, sd, mean - margin, mean + margin


def paired_rank_biserial(x, y):
    """
    Effect size for paired Wilcoxon comparison.

    Positive:
        x tends to be greater than y.

    Negative:
        x tends to be less than y.

    Formula:
        (W+ - W-) / (W+ + W-)
    """

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    differences = x - y

    differences = differences[~np.isnan(differences)]

    differences = differences[differences != 0]

    if len(differences) == 0:
        return 0.0

    abs_diff = np.abs(differences)

    ranks = pd.Series(abs_diff).rank(
        method="average"
    ).to_numpy()

    positive = np.sum(
        ranks[differences > 0]
    )

    negative = np.sum(
        ranks[differences < 0]
    )

    denominator = positive + negative

    if denominator == 0:
        return 0.0

    return (positive - negative) / denominator


def holm_correction(p_values):
    p_values = np.asarray(p_values, dtype=float)

    m = len(p_values)

    order = np.argsort(p_values)

    adjusted = np.empty(m)

    for rank, index in enumerate(order):
        adjusted[index] = min(
            1.0,
            (m - rank) * p_values[index],
        )

    for i in range(1, m):
        previous_index = order[i - 1]
        current_index = order[i]

        adjusted[current_index] = max(
            adjusted[current_index],
            adjusted[previous_index],
        )

    return adjusted


def significance_label(p):
    if pd.isna(p):
        return "NA"

    if p < 0.001:
        return "***"

    if p < 0.01:
        return "**"

    if p < 0.05:
        return "*"

    return "ns"


def get_paired_values(df, controller_a, controller_b, metric):
    """
    Return aligned values using scenario + seed as the
    repeated-measures block.
    """

    pair_keys = ["scenario", "seed"]

    a = (
        df[df["controller"] == controller_a]
        .set_index(pair_keys)[metric]
        .sort_index()
    )

    b = (
        df[df["controller"] == controller_b]
        .set_index(pair_keys)[metric]
        .sort_index()
    )

    common = a.index.intersection(b.index)

    a = a.loc[common]
    b = b.loc[common]

    return (
        a.to_numpy(dtype=float),
        b.to_numpy(dtype=float),
    )


# ============================================================
# VALIDATION
# ============================================================

def validate_data(df):

    required = [
        "scenario",
        "seed",
        "controller",
        *METRICS,
    ]

    missing = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            "Missing required columns: "
            + ", ".join(missing)
        )

    if len(df) != 125:
        raise ValueError(
            f"Expected 125 rows, found {len(df)}."
        )

    counts = df["controller"].value_counts()

    for controller in CONTROLLERS:

        count = int(
            counts.get(controller, 0)
        )

        if count != 25:
            raise ValueError(
                f"{controller}: expected 25 rows, "
                f"found {count}."
            )

    blocks = (
        df.groupby(
            ["scenario", "seed"]
        ).size()
    )

    if len(blocks) != 25:
        raise ValueError(
            f"Expected 25 scenario/seed blocks, "
            f"found {len(blocks)}."
        )

    if not (blocks == 5).all():
        raise ValueError(
            "Every scenario/seed block must contain "
            "exactly five controllers."
        )

    for metric in METRICS:

        if df[metric].isna().any():

            raise ValueError(
                f"{metric} contains missing values."
            )

    print("DATA VALIDATION PASSED")
    print(f"Rows        : {len(df)}")
    print(f"Controllers : {df['controller'].nunique()}")
    print(f"Paired blocks: {len(blocks)}")
    print()


# ============================================================
# DESCRIPTIVE STATISTICS
# ============================================================

def create_descriptive_statistics(df):

    rows = []

    for controller in CONTROLLERS:

        sub = df[
            df["controller"] == controller
        ]

        for metric in METRICS:

            mean, sd, ci_low, ci_high = (
                confidence_interval_95(
                    sub[metric]
                )
            )

            rows.append({
                "controller": controller,
                "metric": metric,
                "n": len(sub),
                "mean": mean,
                "sd": sd,
                "ci95_lower": ci_low,
                "ci95_upper": ci_high,
                "mean_plus_minus_sd":
                    f"{mean:.3f} ± {sd:.3f}",
                "ci95":
                    f"[{ci_low:.3f}, {ci_high:.3f}]",
            })

    result = pd.DataFrame(rows)

    output = (
        OUTPUT_DIR
        / "five_controller_descriptive_statistics.csv"
    )

    result.to_csv(
        output,
        index=False
    )

    print(f"Saved: {output}")

    return result


# ============================================================
# SCENARIO STATISTICS
# ============================================================

def create_scenario_statistics(df):

    rows = []

    for scenario in sorted(
        df["scenario"].unique()
    ):

        for controller in CONTROLLERS:

            sub = df[
                (df["scenario"] == scenario)
                &
                (df["controller"] == controller)
            ]

            for metric in METRICS:

                mean, sd, ci_low, ci_high = (
                    confidence_interval_95(
                        sub[metric]
                    )
                )

                rows.append({
                    "scenario": scenario,
                    "controller": controller,
                    "metric": metric,
                    "n": len(sub),
                    "mean": mean,
                    "sd": sd,
                    "ci95_lower": ci_low,
                    "ci95_upper": ci_high,
                })

    result = pd.DataFrame(rows)

    output = (
        OUTPUT_DIR
        / "five_controller_scenario_statistics.csv"
    )

    result.to_csv(
        output,
        index=False
    )

    print(f"Saved: {output}")

    return result


# ============================================================
# FRIEDMAN TEST
# ============================================================

def create_friedman_statistics(df):

    rows = []

    for metric in METRICS:

        arrays = []

        for controller in CONTROLLERS:

            values, _ = get_paired_values(
                df,
                controller,
                CONTROLLERS[0],
                metric,
            )

            arrays.append(values)

        statistic, p_value = (
            friedmanchisquare(*arrays)
        )

        rows.append({
            "metric": metric,
            "n_blocks": len(arrays[0]),
            "friedman_statistic": statistic,
            "p_value": p_value,
            "significance":
                significance_label(p_value),
        })

    result = pd.DataFrame(rows)

    output = (
        OUTPUT_DIR
        / "five_controller_friedman_tests.csv"
    )

    result.to_csv(
        output,
        index=False
    )

    print(f"Saved: {output}")

    return result


# ============================================================
# PAIRWISE WILCOXON
# ============================================================

def create_pairwise_wilcoxon(df):

    controller_pairs = list(
        itertools.combinations(
            CONTROLLERS,
            2,
        )
    )

    rows = []

    for metric in METRICS:

        temporary = []

        for controller_a, controller_b in controller_pairs:

            a, b = get_paired_values(
                df,
                controller_a,
                controller_b,
                metric,
            )

            differences = a - b

            nonzero = differences[
                differences != 0
            ]

            if len(nonzero) == 0:

                statistic = 0.0
                p_value = 1.0

            else:

                result = wilcoxon(
                    a,
                    b,
                    zero_method="wilcox",
                    alternative="two-sided",
                    method="auto",
                )

                statistic = result.statistic
                p_value = result.pvalue

            effect = paired_rank_biserial(
                a,
                b,
            )

            mean_difference = np.mean(
                differences
            )

            temporary.append({
                "metric": metric,
                "controller_a": controller_a,
                "controller_b": controller_b,
                "n_pairs": len(a),
                "mean_difference_a_minus_b":
                    mean_difference,
                "wilcoxon_statistic":
                    statistic,
                "raw_p_value":
                    p_value,
                "rank_biserial_effect":
                    effect,
            })

        p_values = [
            row["raw_p_value"]
            for row in temporary
        ]

        adjusted = holm_correction(
            p_values
        )

        for row, adjusted_p in zip(
            temporary,
            adjusted,
        ):

            row["holm_adjusted_p_value"] = (
                adjusted_p
            )

            row["significance"] = (
                significance_label(
                    adjusted_p
                )
            )

            rows.append(row)

    result = pd.DataFrame(rows)

    output = (
        OUTPUT_DIR
        / "five_controller_pairwise_wilcoxon_corrected.csv"
    )

    result.to_csv(
        output,
        index=False
    )

    print(f"Saved: {output}")

    return result


# ============================================================
# ML VS BASELINES
# ============================================================

def create_ml_vs_baseline_table(df):

    baselines = [
        "fixed_time",
        "rule_based_adaptive",
    ]

    ml_controllers = [
        "decision_tree",
        "random_forest",
        "xgboost",
    ]

    rows = []

    for baseline in baselines:

        for ml_controller in ml_controllers:

            for metric in METRICS:

                baseline_values, ml_values = (
                    get_paired_values(
                        df,
                        baseline,
                        ml_controller,
                        metric,
                    )
                )

                # Positive improvement means the ML
                # controller is better than baseline.
                if LOWER_IS_BETTER[metric]:

                    improvement = (
                        baseline_values
                        - ml_values
                    )

                else:

                    improvement = (
                        ml_values
                        - baseline_values
                    )

                mean_difference = np.mean(
                    improvement
                )

                baseline_mean = np.mean(
                    baseline_values
                )

                ml_mean = np.mean(
                    ml_values
                )

                if baseline_mean != 0:

                    percentage_improvement = (
                        mean_difference
                        / baseline_mean
                        * 100
                    )

                else:

                    percentage_improvement = np.nan

                nonzero = (
                    (ml_values - baseline_values)
                    != 0
                )

                if np.sum(nonzero) == 0:

                    statistic = 0.0
                    p_value = 1.0

                else:

                    result = wilcoxon(
                        ml_values,
                        baseline_values,
                        zero_method="wilcox",
                        alternative="two-sided",
                        method="auto",
                    )

                    statistic = result.statistic
                    p_value = result.pvalue

                effect = paired_rank_biserial(
                    ml_values,
                    baseline_values,
                )

                rows.append({
                    "baseline": baseline,
                    "ml_controller":
                        ml_controller,
                    "metric": metric,
                    "n_pairs":
                        len(ml_values),
                    "baseline_mean":
                        baseline_mean,
                    "ml_mean":
                        ml_mean,
                    "mean_improvement":
                        mean_difference,
                    "percentage_improvement":
                        percentage_improvement,
                    "wilcoxon_statistic":
                        statistic,
                    "raw_p_value":
                        p_value,
                    "rank_biserial_effect":
                        effect,
                })

    result = pd.DataFrame(rows)

    # Holm correction is performed separately for
    # each baseline × metric family.
    result[
        "holm_adjusted_p_value"
    ] = np.nan

    for baseline in baselines:

        for metric in METRICS:

            mask = (
                (result["baseline"] == baseline)
                &
                (result["metric"] == metric)
            )

            p_values = result.loc[
                mask,
                "raw_p_value"
            ].to_numpy()

            result.loc[
                mask,
                "holm_adjusted_p_value"
            ] = holm_correction(
                p_values
            )

    result["significance"] = (
        result["holm_adjusted_p_value"]
        .apply(significance_label)
    )

    result["better_than_baseline"] = (
        result["mean_improvement"] > 0
    )

    output = (
        OUTPUT_DIR
        / "ml_vs_baseline_publication_table.csv"
    )

    result.to_csv(
        output,
        index=False
    )

    print(f"Saved: {output}")

    return result


# ============================================================
# BEST CONTROLLER
# ============================================================

def create_best_controller_table(df):

    rows = []

    for metric in METRICS:

        means = (
            df.groupby("controller")[metric]
            .mean()
        )

        if LOWER_IS_BETTER[metric]:

            best = means.idxmin()

        else:

            best = means.idxmax()

        rows.append({
            "metric": metric,
            "best_controller": best,
            "best_mean": means[best],
        })

    result = pd.DataFrame(rows)

    output = (
        OUTPUT_DIR
        / "five_controller_best_by_metric.csv"
    )

    result.to_csv(
        output,
        index=False
    )

    print(f"Saved: {output}")

    return result


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("FlowSync AI - Corrected Publication Statistics")
    print("=" * 70)
    print()

    if not INPUT_FILE.exists():

        raise FileNotFoundError(
            f"Results file not found:\n{INPUT_FILE}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    df = pd.read_csv(
        INPUT_FILE
    )

    validate_data(df)

    print(
        "Creating descriptive statistics..."
    )

    descriptive = (
        create_descriptive_statistics(df)
    )

    print(
        "Creating scenario statistics..."
    )

    scenario = (
        create_scenario_statistics(df)
    )

    print(
        "Running Friedman tests..."
    )

    friedman = (
        create_friedman_statistics(df)
    )

    print(
        "Running corrected pairwise Wilcoxon tests..."
    )

    pairwise = (
        create_pairwise_wilcoxon(df)
    )

    print(
        "Creating ML vs baseline table..."
    )

    ml_baseline = (
        create_ml_vs_baseline_table(df)
    )

    print(
        "Identifying best controller..."
    )

    best = (
        create_best_controller_table(df)
    )

    print()
    print("=" * 70)
    print("CORRECTED STATISTICAL ANALYSIS COMPLETE")
    print("=" * 70)
    print()

    print("BEST CONTROLLER BY METRIC")
    print("-" * 70)

    print(
        best.to_string(
            index=False
        )
    )

    print()
    print("ML VS RULE-BASED ADAPTIVE")
    print("-" * 70)

    ml_rule = ml_baseline[
        ml_baseline["baseline"]
        == "rule_based_adaptive"
    ]

    print(
        ml_rule[
            [
                "ml_controller",
                "metric",
                "baseline_mean",
                "ml_mean",
                "mean_improvement",
                "percentage_improvement",
                "holm_adjusted_p_value",
                "rank_biserial_effect",
                "significance",
                "better_than_baseline",
            ]
        ].to_string(
            index=False
        )
    )

    print()
    print("OUTPUT FILES")
    print("-" * 70)

    print(
        "five_controller_descriptive_statistics.csv"
    )

    print(
        "five_controller_scenario_statistics.csv"
    )

    print(
        "five_controller_friedman_tests.csv"
    )

    print(
        "five_controller_pairwise_wilcoxon_corrected.csv"
    )

    print(
        "ml_vs_baseline_publication_table.csv"
    )

    print(
        "five_controller_best_by_metric.csv"
    )


if __name__ == "__main__":
    main()