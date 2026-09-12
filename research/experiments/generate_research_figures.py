from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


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
    / "figures"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# CONTROLLER LABELS
# ============================================================

CONTROLLER_LABELS = {
    "fixed_time": "Fixed-Time",
    "rule_based_adaptive": "Rule-Based Adaptive",
    "decision_tree": "Decision Tree",
    "random_forest": "Random Forest",
    "xgboost": "XGBoost",
}

CONTROLLERS = list(
    CONTROLLER_LABELS.keys()
)


# ============================================================
# METRIC LABELS
# ============================================================

METRIC_LABELS = {
    "avg_waiting_time":
        "Average Waiting Time (s)",

    "avg_travel_time":
        "Average Travel Time (s)",

    "max_queue":
        "Maximum Queue (vehicles)",

    "avg_speed":
        "Average Speed (m/s)",

    "throughput":
        "Throughput (vehicles/hour)",

    "total_stops":
        "Total Stops",

    "stops_per_completed_vehicle":
        "Stops per Completed Vehicle",

    "completion_rate":
        "Completion Rate (%)",
}


# ============================================================
# VALIDATION
# ============================================================

def validate(df):

    required = [
        "scenario",
        "seed",
        "controller",
        "completion_rate",
        "avg_waiting_time",
        "avg_travel_time",
        "max_queue",
        "avg_speed",
        "throughput",
        "total_stops",
        "stops_per_completed_vehicle",
    ]

    missing = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            "Missing columns: "
            + ", ".join(missing)
        )

    if len(df) != 125:
        raise ValueError(
            f"Expected 125 rows, found {len(df)}"
        )

    for controller in CONTROLLERS:

        count = (
            df["controller"] == controller
        ).sum()

        if count != 25:
            raise ValueError(
                f"{controller}: expected 25 rows, "
                f"found {count}"
            )

    print("DATA VALIDATION PASSED")
    print(f"Rows: {len(df)}")
    print(
        f"Scenario/seed blocks: "
        f"{df.groupby(['scenario', 'seed']).ngroups}"
    )
    print()


# ============================================================
# SAVE FIGURE
# ============================================================

def save_figure(filename):

    path = OUTPUT_DIR / filename

    plt.tight_layout()

    plt.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    print(f"Saved: {path}")


# ============================================================
# FIGURE 1:
# WAITING TIME
# ============================================================

def plot_waiting_time(df):

    means = (
        df.groupby("controller")[
            "avg_waiting_time"
        ]
        .mean()
        .reindex(CONTROLLERS)
    )

    std = (
        df.groupby("controller")[
            "avg_waiting_time"
        ]
        .std()
        .reindex(CONTROLLERS)
    )

    x = np.arange(len(CONTROLLERS))

    plt.figure(figsize=(9, 6))

    plt.bar(
        x,
        means,
        yerr=std,
        capsize=4,
    )

    plt.xticks(
        x,
        [
            CONTROLLER_LABELS[c]
            for c in CONTROLLERS
        ],
        rotation=20,
        ha="right",
    )

    plt.ylabel(
        METRIC_LABELS["avg_waiting_time"]
    )

    plt.title(
        "Average Waiting Time by Traffic Signal Controller"
    )

    plt.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        "figure_1_average_waiting_time.png"
    )


# ============================================================
# FIGURE 2:
# TRAVEL TIME
# ============================================================

def plot_travel_time(df):

    means = (
        df.groupby("controller")[
            "avg_travel_time"
        ]
        .mean()
        .reindex(CONTROLLERS)
    )

    std = (
        df.groupby("controller")[
            "avg_travel_time"
        ]
        .std()
        .reindex(CONTROLLERS)
    )

    x = np.arange(len(CONTROLLERS))

    plt.figure(figsize=(9, 6))

    plt.bar(
        x,
        means,
        yerr=std,
        capsize=4,
    )

    plt.xticks(
        x,
        [
            CONTROLLER_LABELS[c]
            for c in CONTROLLERS
        ],
        rotation=20,
        ha="right",
    )

    plt.ylabel(
        METRIC_LABELS["avg_travel_time"]
    )

    plt.title(
        "Average Travel Time by Traffic Signal Controller"
    )

    plt.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        "figure_2_average_travel_time.png"
    )


# ============================================================
# FIGURE 3:
# MAXIMUM QUEUE
# ============================================================

def plot_max_queue(df):

    means = (
        df.groupby("controller")[
            "max_queue"
        ]
        .mean()
        .reindex(CONTROLLERS)
    )

    std = (
        df.groupby("controller")[
            "max_queue"
        ]
        .std()
        .reindex(CONTROLLERS)
    )

    x = np.arange(len(CONTROLLERS))

    plt.figure(figsize=(9, 6))

    plt.bar(
        x,
        means,
        yerr=std,
        capsize=4,
    )

    plt.xticks(
        x,
        [
            CONTROLLER_LABELS[c]
            for c in CONTROLLERS
        ],
        rotation=20,
        ha="right",
    )

    plt.ylabel(
        METRIC_LABELS["max_queue"]
    )

    plt.title(
        "Maximum Queue by Traffic Signal Controller"
    )

    plt.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        "figure_3_maximum_queue.png"
    )


# ============================================================
# FIGURE 4:
# AVERAGE SPEED
# ============================================================

def plot_average_speed(df):

    means = (
        df.groupby("controller")[
            "avg_speed"
        ]
        .mean()
        .reindex(CONTROLLERS)
    )

    std = (
        df.groupby("controller")[
            "avg_speed"
        ]
        .std()
        .reindex(CONTROLLERS)
    )

    x = np.arange(len(CONTROLLERS))

    plt.figure(figsize=(9, 6))

    plt.bar(
        x,
        means,
        yerr=std,
        capsize=4,
    )

    plt.xticks(
        x,
        [
            CONTROLLER_LABELS[c]
            for c in CONTROLLERS
        ],
        rotation=20,
        ha="right",
    )

    plt.ylabel(
        METRIC_LABELS["avg_speed"]
    )

    plt.title(
        "Average Speed by Traffic Signal Controller"
    )

    plt.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        "figure_4_average_speed.png"
    )


# ============================================================
# FIGURE 5:
# THROUGHPUT
# ============================================================

def plot_throughput(df):

    means = (
        df.groupby("controller")[
            "throughput"
        ]
        .mean()
        .reindex(CONTROLLERS)
    )

    std = (
        df.groupby("controller")[
            "throughput"
        ]
        .std()
        .reindex(CONTROLLERS)
    )

    x = np.arange(len(CONTROLLERS))

    plt.figure(figsize=(9, 6))

    plt.bar(
        x,
        means,
        yerr=std,
        capsize=4,
    )

    plt.xticks(
        x,
        [
            CONTROLLER_LABELS[c]
            for c in CONTROLLERS
        ],
        rotation=20,
        ha="right",
    )

    plt.ylabel(
        METRIC_LABELS["throughput"]
    )

    plt.title(
        "Traffic Throughput by Signal Controller"
    )

    plt.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        "figure_5_throughput.png"
    )


# ============================================================
# FIGURE 6:
# WAITING TIME ACROSS SCENARIOS
# ============================================================

def plot_scenario_waiting(df):

    scenarios = sorted(
        df["scenario"].unique()
    )

    x = np.arange(len(scenarios))

    width = 0.15

    plt.figure(figsize=(11, 6))

    for i, controller in enumerate(
        CONTROLLERS
    ):

        values = []

        for scenario in scenarios:

            subset = df[
                (df["scenario"] == scenario)
                &
                (
                    df["controller"]
                    == controller
                )
            ]

            values.append(
                subset[
                    "avg_waiting_time"
                ].mean()
            )

        offset = (
            i - (len(CONTROLLERS) - 1) / 2
        ) * width

        plt.bar(
            x + offset,
            values,
            width=width,
            label=CONTROLLER_LABELS[
                controller
            ],
        )

    plt.xticks(
        x,
        [
            scenario.replace(
                "_",
                " "
            ).title()
            for scenario in scenarios
        ],
    )

    plt.ylabel(
        METRIC_LABELS["avg_waiting_time"]
    )

    plt.title(
        "Average Waiting Time Across Traffic Scenarios"
    )

    plt.legend()

    plt.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        "figure_6_waiting_time_by_scenario.png"
    )


# ============================================================
# FIGURE 7:
# TRAVEL TIME ACROSS SCENARIOS
# ============================================================

def plot_scenario_travel(df):

    scenarios = sorted(
        df["scenario"].unique()
    )

    x = np.arange(len(scenarios))

    width = 0.15

    plt.figure(figsize=(11, 6))

    for i, controller in enumerate(
        CONTROLLERS
    ):

        values = []

        for scenario in scenarios:

            subset = df[
                (df["scenario"] == scenario)
                &
                (
                    df["controller"]
                    == controller
                )
            ]

            values.append(
                subset[
                    "avg_travel_time"
                ].mean()
            )

        offset = (
            i - (len(CONTROLLERS) - 1) / 2
        ) * width

        plt.bar(
            x + offset,
            values,
            width=width,
            label=CONTROLLER_LABELS[
                controller
            ],
        )

    plt.xticks(
        x,
        [
            scenario.replace(
                "_",
                " "
            ).title()
            for scenario in scenarios
        ],
    )

    plt.ylabel(
        METRIC_LABELS["avg_travel_time"]
    )

    plt.title(
        "Average Travel Time Across Traffic Scenarios"
    )

    plt.legend()

    plt.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        "figure_7_travel_time_by_scenario.png"
    )


# ============================================================
# FIGURE 8:
# RELATIVE PERFORMANCE VS FIXED-TIME
# ============================================================

def plot_improvement_vs_fixed(df):

    metrics = [
        "avg_waiting_time",
        "avg_travel_time",
        "max_queue",
        "avg_speed",
        "throughput",
    ]

    labels = [
        "Waiting Time",
        "Travel Time",
        "Max Queue",
        "Speed",
        "Throughput",
    ]

    baseline = (
        df[
            df["controller"]
            == "fixed_time"
        ]
        .set_index(
            ["scenario", "seed"]
        )
    )

    ml_controllers = [
        "rule_based_adaptive",
        "decision_tree",
        "random_forest",
        "xgboost",
    ]

    improvements = {
        controller: []
        for controller in ml_controllers
    }

    for metric in metrics:

        baseline_values = baseline[
            metric
        ].to_numpy()

        for controller in ml_controllers:

            current = (
                df[
                    df["controller"]
                    == controller
                ]
                .set_index(
                    ["scenario", "seed"]
                )
                .loc[
                    baseline.index,
                    metric,
                ]
                .to_numpy()
            )

            if metric in [
                "avg_waiting_time",
                "avg_travel_time",
                "max_queue",
            ]:

                improvement = (
                    (
                        baseline_values
                        - current
                    )
                    / baseline_values
                    * 100
                )

            else:

                improvement = (
                    (
                        current
                        - baseline_values
                    )
                    / baseline_values
                    * 100
                )

            improvements[
                controller
            ].append(
                np.mean(improvement)
            )

    x = np.arange(len(metrics))

    width = 0.18

    plt.figure(figsize=(11, 6))

    for i, controller in enumerate(
        ml_controllers
    ):

        offset = (
            i - 1.5
        ) * width

        plt.bar(
            x + offset,
            improvements[controller],
            width=width,
            label=CONTROLLER_LABELS[
                controller
            ],
        )

    plt.axhline(
        0,
        linewidth=1,
    )

    plt.xticks(
        x,
        labels,
    )

    plt.ylabel(
        "Improvement vs Fixed-Time (%)"
    )

    plt.title(
        "Relative Performance Improvement vs Fixed-Time Control"
    )

    plt.legend()

    plt.grid(
        axis="y",
        alpha=0.25,
    )

    save_figure(
        "figure_8_improvement_vs_fixed_time.png"
    )


# ============================================================
# SUMMARY TABLE
# ============================================================

def create_summary_table(df):

    rows = []

    for controller in CONTROLLERS:

        sub = df[
            df["controller"]
            == controller
        ]

        rows.append({
            "controller": controller,
            "completion_rate_mean":
                sub["completion_rate"].mean(),
            "waiting_time_mean":
                sub["avg_waiting_time"].mean(),
            "travel_time_mean":
                sub["avg_travel_time"].mean(),
            "max_queue_mean":
                sub["max_queue"].mean(),
            "speed_mean":
                sub["avg_speed"].mean(),
            "throughput_mean":
                sub["throughput"].mean(),
            "total_stops_mean":
                sub["total_stops"].mean(),
            "stops_per_vehicle_mean":
                sub[
                    "stops_per_completed_vehicle"
                ].mean(),
        })

    result = pd.DataFrame(rows)

    output = (
        PROJECT_ROOT
        / "research"
        / "results"
        / "publication_controller_summary.csv"
    )

    result.to_csv(
        output,
        index=False
    )

    print(
        f"Saved: {output}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("FlowSync AI - Research Figure Generation")
    print("=" * 70)
    print()

    if not INPUT_FILE.exists():

        raise FileNotFoundError(
            f"Results file not found:\n{INPUT_FILE}"
        )

    df = pd.read_csv(
        INPUT_FILE
    )

    validate(df)

    print(
        "Generating figures..."
    )
    print()

    plot_waiting_time(df)

    plot_travel_time(df)

    plot_max_queue(df)

    plot_average_speed(df)

    plot_throughput(df)

    plot_scenario_waiting(df)

    plot_scenario_travel(df)

    plot_improvement_vs_fixed(df)

    create_summary_table(df)

    print()
    print("=" * 70)
    print("FIGURE GENERATION COMPLETE")
    print("=" * 70)
    print()
    print(
        f"Figures directory:\n{OUTPUT_DIR}"
    )


if __name__ == "__main__":
    main()