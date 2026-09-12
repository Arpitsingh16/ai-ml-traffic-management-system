"""
FlowSync AI - ML Dataset Inspection

Validates the generated ML dataset before model training.

Checks:
1. Dataset size and columns.
2. Missing values.
3. Target (optimal green time) distribution.
4. Numeric feature statistics.
5. Target distribution by scenario.
6. Target distribution by traffic-light phase.
7. Feature correlations with the target.
"""

from pathlib import Path
import pandas as pd


# ------------------------------------------------------------
# Dataset path
# ------------------------------------------------------------

DATASET_PATH = Path("research/results/ml_dataset.csv")


# ------------------------------------------------------------
# Main inspection
# ------------------------------------------------------------

def main():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH.resolve()}"
        )

    df = pd.read_csv(DATASET_PATH)

    TARGET = "optimal_green_time"

    print("=" * 60)
    print("ML DATASET INSPECTION")
    print("=" * 60)

    print(f"\nRows: {len(df)}")
    print(f"Columns: {len(df.columns)}")

    print("\nColumns:")
    for column in df.columns:
        print(f"  - {column}")

    # --------------------------------------------------------
    # Missing values
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("MISSING VALUES")
    print("=" * 60)

    missing = df.isnull().sum()

    if missing.sum() == 0:
        print("No missing values.")
    else:
        print(missing[missing > 0])

    # --------------------------------------------------------
    # Target summary
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("TARGET: OPTIMAL GREEN TIME")
    print("=" * 60)

    target = df[TARGET]

    print(f"Minimum: {target.min():.2f}")
    print(f"Maximum: {target.max():.2f}")
    print(f"Mean:    {target.mean():.2f}")
    print(f"Median:  {target.median():.2f}")
    print(f"Std:     {target.std():.2f}")

    print("\nTarget distribution:")

    distribution = (
        target.value_counts()
        .sort_index()
    )

    print(distribution.to_string())

    print("\nTarget percentage:")

    percentages = (
        target.value_counts(normalize=True)
        .sort_index()
        .mul(100)
    )

    for value, percentage in percentages.items():
        print(f"  {int(value)} s : {percentage:.1f}%")

    # --------------------------------------------------------
    # Class imbalance check
    # --------------------------------------------------------

    print("\nClass balance assessment:")

    max_percentage = percentages.max()

    if max_percentage > 50:
        print(
            f"WARNING: Majority class occupies "
            f"{max_percentage:.1f}% of the dataset."
        )
    else:
        print("PASS: Target distribution is reasonably diverse.")

    # --------------------------------------------------------
    # Numeric summary
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("NUMERIC FEATURE SUMMARY")
    print("=" * 60)

    numeric_columns = df.select_dtypes(include="number").columns

    print(
        df[numeric_columns]
        .describe()
        .round(2)
        .to_string()
    )

    # --------------------------------------------------------
    # Scenario summary
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("TARGET BY SCENARIO")
    print("=" * 60)

    scenario_summary = (
        df.groupby("scenario")[TARGET]
        .agg(["count", "mean", "std", "min", "max"])
        .round(2)
    )

    print(scenario_summary.to_string())

    # --------------------------------------------------------
    # Phase summary
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("TARGET BY SCENARIO AND PHASE")
    print("=" * 60)

    phase_summary = (
        df.groupby(
            ["scenario", "current_phase"]
        )[TARGET]
        .agg(["count", "mean", "std", "min", "max"])
        .round(2)
    )

    print(phase_summary.to_string())

    # --------------------------------------------------------
    # Target counts per scenario
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("TARGET COUNTS BY SCENARIO")
    print("=" * 60)

    pivot = (
        df.pivot_table(
            index="scenario",
            columns=TARGET,
            aggfunc="size",
            fill_value=0,
        )
        .sort_index(axis=1)
    )

    print(pivot.to_string())

    # --------------------------------------------------------
    # Feature correlations
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("FEATURE CORRELATION WITH OPTIMAL GREEN TIME")
    print("=" * 60)

    correlations = (
        df[numeric_columns]
        .corr(numeric_only=True)[TARGET]
        .drop(TARGET)
        .sort_values(
            key=lambda series: series.abs(),
            ascending=False,
        )
        .round(3)
    )

    print(correlations.to_string())

    # --------------------------------------------------------
    # Top correlated features
    # --------------------------------------------------------

    print("\nTop 5 strongest correlations:")

    for feature, corr in correlations.head(5).items():
        print(f"  {feature:<28} {corr:+.3f}")

    # --------------------------------------------------------
    # Dataset quality checks
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("DATASET QUALITY CHECKS")
    print("=" * 60)

    checks = []

    checks.append(
        ("Rows == 500", len(df) == 500)
    )

    checks.append(
        ("No missing values", missing.sum() == 0)
    )

    checks.append(
        (
            "Target has multiple values",
            target.nunique() > 2,
        )
    )

    checks.append(
        (
            "Target min >= 10",
            target.min() >= 10,
        )
    )

    checks.append(
        (
            "Target max <= 60",
            target.max() <= 60,
        )
    )

    checks.append(
        (
            "Five scenarios present",
            df["scenario"].nunique() == 5,
        )
    )

    checks.append(
        (
            "Five random seeds present",
            df["seed"].nunique() == 5,
        )
    )

    passed = 0

    for name, result in checks:

        status = "PASS" if result else "FAIL"

        print(f"{name:<35} {status}")

        if result:
            passed += 1

    print("\nChecks passed:", passed, "/", len(checks))

    print("\n" + "=" * 60)

    if passed == len(checks):
        print("ML DATASET INSPECTION: PASS")
    else:
        print("ML DATASET INSPECTION: FAIL")

    print("=" * 60)


if __name__ == "__main__":
    main()