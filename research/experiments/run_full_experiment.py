from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ROUTE_DIR = (
    PROJECT_ROOT
    / "research"
    / "experiments"
    / "generated_routes"
)

RESULTS_DIR = (
    PROJECT_ROOT
    / "research"
    / "results"
)

OUTPUT_FILE = (
    RESULTS_DIR
    / "five_controller_comparison.csv"
)


# ============================================================
# EXPERIMENT DESIGN
# ============================================================

SCENARIOS = {
    "low": {
        "north": 150,
        "south": 150,
        "east": 150,
        "west": 150,
    },

    "balanced": {
        "north": 300,
        "south": 300,
        "east": 300,
        "west": 300,
    },

    "high": {
        "north": 450,
        "south": 450,
        "east": 450,
        "west": 450,
    },

    "north_heavy": {
        "north": 600,
        "south": 200,
        "east": 300,
        "west": 300,
    },

    "east_heavy": {
        "north": 300,
        "south": 300,
        "east": 600,
        "west": 200,
    },
}


SEEDS = [
    1,
    2,
    3,
    4,
    5,
]


CONTROLLERS = [
    "fixed_time",
    "rule_based_adaptive",
    "decision_tree",
    "random_forest",
    "xgboost",
]


EXPECTED_RUNS = (
    len(SCENARIOS)
    * len(SEEDS)
    * len(CONTROLLERS)
)


EXPECTED_PAIRS = (
    len(SCENARIOS)
    * len(SEEDS)
)


# ============================================================
# IMPORT PROJECT RUNNER
# ============================================================

sys.path.insert(
    0,
    str(
        PROJECT_ROOT
        / "research"
        / "experiments"
    ),
)

from run_controller import (  # noqa: E402
    ControllerExperimentRunner,
)


# ============================================================
# RESULT COLUMNS
# ============================================================

RESULT_COLUMNS = [
    "scenario",
    "seed",
    "controller",
    "status",
    "error",
    "scheduled",
    "completed",
    "completion_rate",
    "avg_waiting_time",
    "avg_travel_time",
    "max_queue",
    "avg_speed",
    "throughput",
    "total_stops",
    "stops_per_completed_vehicle",
]


# ============================================================
# EXACT METRIC MAPPING
# ============================================================

# The ControllerExperimentRunner returns the metric names
# produced by MetricsCollector.calculate_results().
#
# These are mapped into the standardized CSV column names.

METRIC_MAPPING = {
    "scheduled": "scheduled_vehicles",

    "completed": "completed_vehicles",

    "completion_rate": "completion_rate_percent",

    "avg_waiting_time": "average_waiting_time_s",

    "avg_travel_time": "average_travel_time_s",

    "max_queue": "maximum_queue_vehicles",

    "avg_speed": "average_speed_mps",

    "throughput": "throughput_vph",

    "total_stops": "total_stops",

    "stops_per_completed_vehicle": (
        "average_stops_per_completed_vehicle"
    ),
}


# ============================================================
# ROUTE FILE DISCOVERY
# ============================================================

def find_route_file(
    scenario: str,
    seed: int,
) -> Path | None:
    """
    Find the route file for a scenario and seed.

    Expected naming convention:

        <scenario>_seed_<seed>.rou.xml

    A few alternate naming conventions are also supported.
    """

    candidates = [
        (
            ROUTE_DIR
            / f"{scenario}_seed_{seed}.rou.xml"
        ),

        (
            ROUTE_DIR
            / f"{scenario}_seed{seed}.rou.xml"
        ),

        (
            ROUTE_DIR
            / f"{scenario}-{seed}.rou.xml"
        ),

        (
            ROUTE_DIR
            / f"{scenario}_{seed}.rou.xml"
        ),
    ]

    for candidate in candidates:

        if candidate.exists():
            return candidate

    # --------------------------------------------------------
    # Fallback search
    # --------------------------------------------------------

    if ROUTE_DIR.exists():

        for path in ROUTE_DIR.glob(
            "*.rou.xml"
        ):

            name = path.name.lower()

            if scenario.lower() not in name:
                continue

            seed_patterns = [
                rf"seed[_-]?{seed}(?:\D|$)",
                rf"[_-]{seed}\.rou\.xml$",
            ]

            if any(
                re.search(
                    pattern,
                    name,
                )
                for pattern in seed_patterns
            ):
                return path

    return None


def discover_routes() -> Dict[
    Tuple[str, int],
    Path,
]:
    """
    Discover all expected route files.
    """

    routes: Dict[
        Tuple[str, int],
        Path,
    ] = {}

    for scenario in SCENARIOS:

        for seed in SEEDS:

            route = find_route_file(
                scenario,
                seed,
            )

            if route is not None:

                routes[
                    (scenario, seed)
                ] = route

    return routes


# ============================================================
# RESULT FILE HANDLING
# ============================================================

def create_empty_results() -> pd.DataFrame:
    """
    Create an empty standardized results DataFrame.
    """

    return pd.DataFrame(
        columns=RESULT_COLUMNS
    )


def load_previous_results() -> pd.DataFrame:
    """
    Load an existing result file.

    This function also handles the old incorrectly mapped
    CSV. Such rows are NOT treated as valid completed runs
    because their traffic metrics are missing.
    """

    if not OUTPUT_FILE.exists():

        return create_empty_results()

    try:

        df = pd.read_csv(
            OUTPUT_FILE
        )

    except Exception as exc:

        print()
        print(
            "WARNING: Existing result CSV "
            "could not be read."
        )
        print(
            f"Reason: {exc}"
        )
        print(
            "Starting a new result table."
        )
        print()

        return create_empty_results()

    # --------------------------------------------------------
    # Ensure all expected columns exist.
    # --------------------------------------------------------

    for column in RESULT_COLUMNS:

        if column not in df.columns:

            df[column] = pd.NA

    df = df[
        RESULT_COLUMNS
    ].copy()

    # --------------------------------------------------------
    # IMPORTANT:
    #
    # Old rows marked success but containing missing metrics
    # are invalid and MUST be rerun.
    # --------------------------------------------------------

    metric_columns = [
        "scheduled",
        "completed",
        "completion_rate",
        "avg_waiting_time",
        "avg_travel_time",
        "max_queue",
        "avg_speed",
        "throughput",
        "total_stops",
        "stops_per_completed_vehicle",
    ]

    valid_metric_mask = (
        df[metric_columns]
        .notna()
        .all(axis=1)
    )

    invalid_success_mask = (
        (df["status"] == "success")
        & (~valid_metric_mask)
    )

    invalid_count = int(
        invalid_success_mask.sum()
    )

    if invalid_count > 0:

        print()
        print(
            f"INFO: Found {invalid_count} "
            "old success rows with missing metrics."
        )
        print(
            "Those rows will be ignored and rerun."
        )
        print()

        df.loc[
            invalid_success_mask,
            "status",
        ] = "invalid_previous"

    return df


def save_results(
    df: pd.DataFrame,
) -> None:
    """
    Save results atomically.

    This prevents an interrupted write from destroying
    the existing CSV.
    """

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    temp_file = (
        RESULTS_DIR
        / "five_controller_comparison.tmp.csv"
    )

    df.to_csv(
        temp_file,
        index=False,
    )

    temp_file.replace(
        OUTPUT_FILE
    )


def has_successful_result(
    df: pd.DataFrame,
    scenario: str,
    seed: int,
    controller: str,
) -> bool:
    """
    Return True only if a complete successful result exists.
    """

    if df.empty:
        return False

    matches = df[
        (df["scenario"] == scenario)
        & (df["seed"] == seed)
        & (df["controller"] == controller)
        & (df["status"] == "success")
    ]

    if matches.empty:
        return False

    metric_columns = [
        "scheduled",
        "completed",
        "completion_rate",
        "avg_waiting_time",
        "avg_travel_time",
        "max_queue",
        "avg_speed",
        "throughput",
        "total_stops",
        "stops_per_completed_vehicle",
    ]

    # Only skip if ALL important metrics exist.
    valid_rows = (
        matches[
            metric_columns
        ]
        .notna()
        .all(axis=1)
    )

    return bool(
        valid_rows.any()
    )


def remove_previous_result(
    df: pd.DataFrame,
    scenario: str,
    seed: int,
    controller: str,
) -> pd.DataFrame:
    """
    Remove any previous record for the same
    scenario/seed/controller combination.

    This guarantees one clean row per experiment.
    """

    if df.empty:
        return df

    mask = ~(
        (df["scenario"] == scenario)
        & (df["seed"] == seed)
        & (df["controller"] == controller)
    )

    return df.loc[
        mask
    ].copy()


def append_result(
    df: pd.DataFrame,
    result: dict,
) -> pd.DataFrame:
    """
    Append one standardized result row.
    """

    row = {}

    for column in RESULT_COLUMNS:

        row[column] = result.get(
            column,
            None,
        )

    return pd.concat(
        [
            df,
            pd.DataFrame([row]),
        ],
        ignore_index=True,
    )


# ============================================================
# CONTROLLER EXECUTION
# ============================================================

def run_single_experiment(
    scenario: str,
    seed: int,
    controller: str,
    route_file: Path,
) -> dict:
    """
    Execute one SUMO experiment and correctly map
    all returned metrics.
    """

    runner = ControllerExperimentRunner(
        route_file=str(
            route_file
        ),
        controller_name=controller,
        seed=seed,
    )

    metrics = runner.run()

    # --------------------------------------------------------
    # Basic result information
    # --------------------------------------------------------

    result = {
        "scenario": scenario,
        "seed": seed,
        "controller": controller,
        "status": "success",
        "error": "",
    }

    # --------------------------------------------------------
    # CORRECT metric mapping
    # --------------------------------------------------------

    for (
        csv_name,
        result_name,
    ) in METRIC_MAPPING.items():

        if result_name not in metrics:

            raise KeyError(
                "Expected metric "
                f"'{result_name}' was not returned "
                "by ControllerExperimentRunner."
            )

        result[csv_name] = (
            metrics[result_name]
        )

    # --------------------------------------------------------
    # Validate that numerical metrics were actually captured.
    # --------------------------------------------------------

    required_metrics = [
        "scheduled",
        "completed",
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
        key
        for key in required_metrics
        if result.get(key) is None
    ]

    if missing:

        raise ValueError(
            "Experiment returned missing metrics: "
            + ", ".join(missing)
        )

    return result


# ============================================================
# DRY RUN
# ============================================================

def perform_dry_run() -> bool:
    """
    Validate configuration without starting SUMO.
    """

    print("=" * 70)
    print(
        "FlowSync AI - "
        "5-Controller Experiment Dry Run"
    )
    print("=" * 70)

    print()
    print(
        f"Project root : {PROJECT_ROOT}"
    )
    print(
        f"Route folder : {ROUTE_DIR}"
    )
    print(
        f"Output file  : {OUTPUT_FILE}"
    )

    print()
    print("Scenarios:")

    for (
        scenario,
        demand,
    ) in SCENARIOS.items():

        print(
            f"  {scenario:15s} "
            f"{demand}"
        )

    print()
    print(
        f"Seeds         : {SEEDS}"
    )
    print(
        f"Controllers   : {CONTROLLERS}"
    )
    print(
        f"Expected runs : {EXPECTED_RUNS}"
    )
    print(
        f"Expected pairs: {EXPECTED_PAIRS}"
    )

    # --------------------------------------------------------
    # Routes
    # --------------------------------------------------------

    print()
    print("Checking route files...")
    print("-" * 70)

    routes = discover_routes()

    missing = []

    for scenario in SCENARIOS:

        for seed in SEEDS:

            key = (
                scenario,
                seed,
            )

            if key in routes:

                print(
                    f"PASS  "
                    f"{scenario:15s} "
                    f"seed {seed}: "
                    f"{routes[key].name}"
                )

            else:

                print(
                    f"FAIL  "
                    f"{scenario:15s} "
                    f"seed {seed}: "
                    "route file missing"
                )

                missing.append(
                    key
                )

    print("-" * 70)

    # --------------------------------------------------------
    # ML models
    # --------------------------------------------------------

    model_paths = {
        "decision_tree": (
            PROJECT_ROOT
            / "research"
            / "models"
            / "decision_tree_green_time.joblib"
        ),

        "random_forest": (
            PROJECT_ROOT
            / "research"
            / "models"
            / "random_forest_green_time.joblib"
        ),

        "xgboost": (
            PROJECT_ROOT
            / "research"
            / "models"
            / "xgboost_green_time.joblib"
        ),
    }

    print()
    print("Checking ML model files...")
    print("-" * 70)

    models_ok = True

    for (
        controller,
        path,
    ) in model_paths.items():

        if path.exists():

            print(
                f"PASS  "
                f"{controller:15s} "
                f"{path.name}"
            )

        else:

            print(
                f"FAIL  "
                f"{controller:15s} "
                f"{path}"
            )

            models_ok = False

    print("-" * 70)

    # --------------------------------------------------------
    # Output directory
    # --------------------------------------------------------

    print()
    print(
        "Checking output directory..."
    )

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print(
        f"PASS  Results directory: "
        f"{RESULTS_DIR}"
    )

    if OUTPUT_FILE.exists():

        try:

            previous = pd.read_csv(
                OUTPUT_FILE
            )

            print(
                f"INFO  Existing results: "
                f"{len(previous)} rows"
            )

        except Exception:

            print(
                "WARNING  Existing result CSV "
                "is unreadable."
            )

    else:

        print(
            "INFO  No previous result CSV found."
        )

    print()

    if missing:

        print(
            "DRY RUN FAILED"
        )
        print()

        print(
            f"Missing {len(missing)} "
            "route file(s)."
        )

        return False

    if not models_ok:

        print(
            "DRY RUN FAILED"
        )

        print(
            "One or more ML model files "
            "are missing."
        )

        return False

    print(
        "DRY RUN PASSED"
    )

    print()

    print(
        f"All {EXPECTED_PAIRS} "
        "scenario/seed combinations "
        "have route files."
    )

    print(
        f"All {len(model_paths)} "
        "ML model files are available."
    )

    print()
    print(
        "Metric mapping validated:"
    )

    for (
        csv_name,
        result_name,
    ) in METRIC_MAPPING.items():

        print(
            f"  {result_name:40s}"
            f" -> {csv_name}"
        )

    print()
    print(
        "No SUMO simulations were started."
    )

    return True


# ============================================================
# FULL EXPERIMENT
# ============================================================

def run_full_experiment() -> None:
    """
    Execute all 125 experiments.

    Existing COMPLETE successful rows are skipped.
    Incomplete/invalid rows are rerun.
    """

    print("=" * 70)
    print(
        "FlowSync AI - "
        "Full 5-Controller Experiment"
    )
    print("=" * 70)

    # --------------------------------------------------------
    # Validate routes
    # --------------------------------------------------------

    routes = discover_routes()

    missing = [
        (
            scenario,
            seed,
        )
        for scenario in SCENARIOS
        for seed in SEEDS
        if (
            scenario,
            seed,
        ) not in routes
    ]

    if missing:

        print()
        print(
            "ERROR: Missing route files:"
        )

        for (
            scenario,
            seed,
        ) in missing:

            print(
                f"  {scenario}, seed {seed}"
            )

        print()
        print(
            "Experiment aborted."
        )

        return

    # --------------------------------------------------------
    # Load existing CSV
    # --------------------------------------------------------

    results = load_previous_results()

    completed_before = sum(
        has_successful_result(
            results,
            scenario,
            seed,
            controller,
        )

        for scenario in SCENARIOS
        for seed in SEEDS
        for controller in CONTROLLERS
    )

    print()
    print(
        f"Expected total runs : "
        f"{EXPECTED_RUNS}"
    )

    print(
        f"Already completed   : "
        f"{completed_before}"
    )

    print(
        f"Remaining runs      : "
        f"{EXPECTED_RUNS - completed_before}"
    )

    print()
    print(
        "Starting experiment..."
    )
    print()

    run_number = completed_before

    try:

        for scenario in SCENARIOS:

            for seed in SEEDS:

                route_file = routes[
                    (scenario, seed)
                ]

                for controller in CONTROLLERS:

                    # ------------------------------------------------
                    # Skip only if the row has ALL metrics.
                    # ------------------------------------------------

                    if has_successful_result(
                        results,
                        scenario,
                        seed,
                        controller,
                    ):

                        print(
                            f"SKIP  "
                            f"{scenario:15s} "
                            f"seed={seed} "
                            f"{controller:22s} "
                            "already completed"
                        )

                        continue

                    run_number += 1

                    print("=" * 70)

                    print(
                        f"RUN "
                        f"{run_number}/"
                        f"{EXPECTED_RUNS} | "
                        f"{scenario} | "
                        f"seed={seed} | "
                        f"{controller}"
                    )

                    print(
                        f"Route: "
                        f"{route_file.name}"
                    )

                    print("=" * 70)

                    # ------------------------------------------------
                    # Remove old invalid/failed row.
                    # ------------------------------------------------

                    results = remove_previous_result(
                        results,
                        scenario,
                        seed,
                        controller,
                    )

                    try:

                        result = run_single_experiment(
                            scenario=scenario,
                            seed=seed,
                            controller=controller,
                            route_file=route_file,
                        )

                        # --------------------------------------------
                        # Add successful result
                        # --------------------------------------------

                        results = append_result(
                            results,
                            result,
                        )

                        # --------------------------------------------
                        # Save immediately
                        # --------------------------------------------

                        save_results(
                            results
                        )

                        print()
                        print(
                            f"PASS  "
                            f"{scenario} | "
                            f"seed={seed} | "
                            f"{controller}"
                        )

                        print()
                        print(
                            f"  Scheduled vehicles : "
                            f"{result['scheduled']}"
                        )

                        print(
                            f"  Completed vehicles : "
                            f"{result['completed']}"
                        )

                        print(
                            f"  Completion rate    : "
                            f"{result['completion_rate']:.3f}%"
                        )

                        print(
                            f"  Avg waiting time   : "
                            f"{result['avg_waiting_time']:.3f}s"
                        )

                        print(
                            f"  Avg travel time    : "
                            f"{result['avg_travel_time']:.3f}s"
                        )

                        print(
                            f"  Max queue          : "
                            f"{result['max_queue']}"
                        )

                        print(
                            f"  Avg speed          : "
                            f"{result['avg_speed']:.3f}m/s"
                        )

                        print(
                            f"  Throughput         : "
                            f"{result['throughput']:.3f} veh/h"
                        )

                        print(
                            f"  Total stops        : "
                            f"{result['total_stops']}"
                        )

                        print(
                            f"  Stops/completed    : "
                            f"{result['stops_per_completed_vehicle']:.3f}"
                        )

                        print()

                    except Exception as exc:

                        # --------------------------------------------
                        # Save failed run.
                        # --------------------------------------------

                        result = {
                            "scenario": scenario,
                            "seed": seed,
                            "controller": controller,
                            "status": "failed",
                            "error": repr(exc),
                        }

                        results = append_result(
                            results,
                            result,
                        )

                        save_results(
                            results
                        )

                        print()
                        print(
                            f"FAIL  "
                            f"{scenario} | "
                            f"seed={seed} | "
                            f"{controller}"
                        )

                        print(
                            f"  Error: {exc}"
                        )

                        print()
                        print(
                            "The failed run has been "
                            "recorded."
                        )

                        print(
                            "It will be retried when "
                            "the experiment is run again."
                        )

                        print()

    except KeyboardInterrupt:

        save_results(
            results
        )

        print()
        print("=" * 70)
        print(
            "EXPERIMENT INTERRUPTED"
        )
        print("=" * 70)
        print()

        print(
            "Results have been saved."
        )

        print(
            "Re-run the same command "
            "to resume."
        )

        return

    # --------------------------------------------------------
    # Final summary
    # --------------------------------------------------------

    successful = int(
        (
            results["status"]
            == "success"
        ).sum()
    )

    failed = int(
        (
            results["status"]
            == "failed"
        ).sum()
    )

    print()
    print("=" * 70)
    print(
        "FULL EXPERIMENT FINISHED"
    )
    print("=" * 70)

    print()
    print(
        f"Expected runs : "
        f"{EXPECTED_RUNS}"
    )

    print(
        f"Successful    : "
        f"{successful}"
    )

    print(
        f"Failed        : "
        f"{failed}"
    )

    print()

    print(
        "Results saved to:"
    )

    print(
        OUTPUT_FILE
    )

    print()

    if successful == EXPECTED_RUNS:

        print(
            "STATUS: PASS - "
            "all 125 runs completed "
            "with numerical metrics."
        )

    else:

        print(
            "STATUS: INCOMPLETE - "
            "some runs failed."
        )


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    parser = argparse.ArgumentParser(
        description=(
            "Run the FlowSync AI "
            "five-controller SUMO experiment."
        )
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Validate route files and "
            "model files without "
            "running SUMO."
        ),
    )

    parser.add_argument(
        "--run",
        action="store_true",
        help=(
            "Run the complete "
            "125-run experiment."
        ),
    )

    args = parser.parse_args()

    if args.dry_run:

        success = perform_dry_run()

        sys.exit(
            0 if success else 1
        )

    if args.run:

        run_full_experiment()

        return

    parser.print_help()

    print()

    print(
        "Use --dry-run first, then "
        "--run after validation."
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()