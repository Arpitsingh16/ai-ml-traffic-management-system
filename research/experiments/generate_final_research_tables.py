from pathlib import Path

import pandas as pd


# ============================================================
# PATHS
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

RESULTS = ROOT / "research" / "results"


# ============================================================
# INPUT FILES
# ============================================================

CONTROLLER_SUMMARY = (
    RESULTS / "publication_controller_summary.csv"
)

DESCRIPTIVE = (
    RESULTS
    / "five_controller_descriptive_statistics.csv"
)

ML_CV = (
    RESULTS
    / "ml_cross_validation_results.csv"
)

ML_BASELINE = (
    RESULTS
    / "ml_vs_baseline_publication_table.csv"
)

FRIEDMAN = (
    RESULTS
    / "five_controller_friedman_tests.csv"
)


# ============================================================
# OUTPUT DIRECTORY
# ============================================================

TABLE_DIR = (
    RESULTS / "final_tables"
)

TABLE_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# TABLE 1
# ML PREDICTION PERFORMANCE
# ============================================================

def create_ml_table():

    df = pd.read_csv(ML_CV)

    # Exact columns produced by
    # ml_cross_validation_results.csv.
    required = [
        "model",
        "MAE_mean_s",
        "MAE_std_s",
        "MAE_CI95_lower_s",
        "MAE_CI95_upper_s",
        "RMSE_mean_s",
        "RMSE_std_s",
        "RMSE_CI95_lower_s",
        "RMSE_CI95_upper_s",
        "R2_mean",
        "R2_std",
        "R2_CI95_lower",
        "R2_CI95_upper",
    ]

    missing = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            "Missing ML CV columns: "
            + ", ".join(missing)
        )

    result = df[required].copy()

    # --------------------------------------------------------
    # Rename columns using ASCII-safe labels.
    #
    # Avoid Unicode characters such as:
    #   +/- symbol
    #   superscript 2
    #
    # This prevents Windows PowerShell encoding artifacts
    # such as "Â±" and "RÂ²".
    # --------------------------------------------------------

    result = result.rename(
        columns={
            "model":
                "Model",

            "MAE_mean_s":
                "MAE Mean (s)",

            "MAE_std_s":
                "MAE SD (s)",

            "MAE_CI95_lower_s":
                "MAE 95% CI Lower (s)",

            "MAE_CI95_upper_s":
                "MAE 95% CI Upper (s)",

            "RMSE_mean_s":
                "RMSE Mean (s)",

            "RMSE_std_s":
                "RMSE SD (s)",

            "RMSE_CI95_lower_s":
                "RMSE 95% CI Lower (s)",

            "RMSE_CI95_upper_s":
                "RMSE 95% CI Upper (s)",

            "R2_mean":
                "R2 Mean",

            "R2_std":
                "R2 SD",

            "R2_CI95_lower":
                "R2 95% CI Lower",

            "R2_CI95_upper":
                "R2 95% CI Upper",
        }
    )

    # --------------------------------------------------------
    # Compact Mean +/- SD columns.
    #
    # ASCII-safe:
    #   3.175 +/- 0.141
    #
    # Instead of Unicode:
    #   3.175 ± 0.141
    # --------------------------------------------------------

    result.insert(
        1,
        "MAE Mean +/- SD",
        result["MAE Mean (s)"].map(
            lambda x: f"{x:.3f}"
        )
        + " +/- "
        + result["MAE SD (s)"].map(
            lambda x: f"{x:.3f}"
        )
    )

    result.insert(
        6,
        "RMSE Mean +/- SD",
        result["RMSE Mean (s)"].map(
            lambda x: f"{x:.3f}"
        )
        + " +/- "
        + result["RMSE SD (s)"].map(
            lambda x: f"{x:.3f}"
        )
    )

    result.insert(
        11,
        "R2 Mean +/- SD",
        result["R2 Mean"].map(
            lambda x: f"{x:.3f}"
        )
        + " +/- "
        + result["R2 SD"].map(
            lambda x: f"{x:.3f}"
        )
    )

    # --------------------------------------------------------
    # Consistent model order.
    # --------------------------------------------------------

    model_order = [
        "Random Forest",
        "XGBoost",
        "Decision Tree",
    ]

    result["Model"] = pd.Categorical(
        result["Model"],
        categories=model_order,
        ordered=True,
    )

    result = (
        result
        .sort_values("Model")
        .reset_index(drop=True)
    )

    # Convert categorical column back to normal text.
    result["Model"] = result["Model"].astype(str)

    # --------------------------------------------------------
    # Save.
    # --------------------------------------------------------

    output = (
        TABLE_DIR
        / "table_1_ml_prediction_performance.csv"
    )

    result.to_csv(
        output,
        index=False,
        encoding="utf-8",
    )

    print(
        f"Saved: {output}"
    )


# ============================================================
# TABLE 2
# CONTROLLER PERFORMANCE
# ============================================================

def create_controller_table():

    df = pd.read_csv(
        CONTROLLER_SUMMARY
    )

    result = df.copy()

    result["controller"] = result[
        "controller"
    ].replace({
        "fixed_time":
            "Fixed-Time",

        "rule_based_adaptive":
            "Rule-Based Adaptive",

        "decision_tree":
            "Decision Tree",

        "random_forest":
            "Random Forest",

        "xgboost":
            "XGBoost",
    })

    result = result.rename(
        columns={
            "completion_rate_mean":
                "Completion Rate (%)",

            "waiting_time_mean":
                "Average Waiting Time (s)",

            "travel_time_mean":
                "Average Travel Time (s)",

            "max_queue_mean":
                "Maximum Queue (vehicles)",

            "speed_mean":
                "Average Speed (m/s)",

            "throughput_mean":
                "Throughput (vehicles/hour)",

            "total_stops_mean":
                "Total Stops",

            "stops_per_vehicle_mean":
                "Stops per Completed Vehicle",
        }
    )

    output = (
        TABLE_DIR
        / "table_2_controller_performance.csv"
    )

    result.to_csv(
        output,
        index=False,
        encoding="utf-8",
    )

    print(
        f"Saved: {output}"
    )


# ============================================================
# TABLE 3
# ML VS RULE-BASED ADAPTIVE
# ============================================================

def create_ml_rule_table():

    df = pd.read_csv(
        ML_BASELINE
    )

    result = df[
        df["baseline"]
        == "rule_based_adaptive"
    ].copy()

    result = result[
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
    ]

    result["ml_controller"] = (
        result["ml_controller"].replace({
            "decision_tree":
                "Decision Tree",

            "random_forest":
                "Random Forest",

            "xgboost":
                "XGBoost",
        })
    )

    output = (
        TABLE_DIR
        / "table_3_ml_vs_rule_based.csv"
    )

    result.to_csv(
        output,
        index=False,
        encoding="utf-8",
    )

    print(
        f"Saved: {output}"
    )


# ============================================================
# TABLE 4
# OMNIBUS STATISTICAL TEST
# ============================================================

def create_friedman_table():

    df = pd.read_csv(
        FRIEDMAN
    )

    result = df[
        [
            "metric",
            "n_blocks",
            "friedman_statistic",
            "p_value",
            "significance",
        ]
    ].copy()

    output = (
        TABLE_DIR
        / "table_4_friedman_tests.csv"
    )

    result.to_csv(
        output,
        index=False,
        encoding="utf-8",
    )

    print(
        f"Saved: {output}"
    )


# ============================================================
# TABLE 5
# DESCRIPTIVE STATISTICS WITH CI
# ============================================================

def create_descriptive_table():

    df = pd.read_csv(
        DESCRIPTIVE
    )

    result = df[
        [
            "controller",
            "metric",
            "n",
            "mean",
            "sd",
            "ci95_lower",
            "ci95_upper",
        ]
    ].copy()

    output = (
        TABLE_DIR
        / "table_5_descriptive_statistics_ci.csv"
    )

    result.to_csv(
        output,
        index=False,
        encoding="utf-8",
    )

    print(
        f"Saved: {output}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("FlowSync AI - Final Research Tables")
    print("=" * 70)
    print()

    # --------------------------------------------------------
    # Check required input files.
    # --------------------------------------------------------

    required = [
        CONTROLLER_SUMMARY,
        DESCRIPTIVE,
        ML_CV,
        ML_BASELINE,
        FRIEDMAN,
    ]

    for file in required:

        if not file.exists():

            raise FileNotFoundError(
                f"Required file not found:\n{file}"
            )

    # --------------------------------------------------------
    # Generate all tables.
    # --------------------------------------------------------

    print(
        "Generating Table 1..."
    )

    create_ml_table()

    print(
        "Generating Table 2..."
    )

    create_controller_table()

    print(
        "Generating Table 3..."
    )

    create_ml_rule_table()

    print(
        "Generating Table 4..."
    )

    create_friedman_table()

    print(
        "Generating Table 5..."
    )

    create_descriptive_table()

    # --------------------------------------------------------
    # Completion message.
    # --------------------------------------------------------

    print()
    print("=" * 70)
    print("FINAL RESEARCH TABLES COMPLETE")
    print("=" * 70)
    print()
    print(
        f"Output directory:\n{TABLE_DIR}"
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()