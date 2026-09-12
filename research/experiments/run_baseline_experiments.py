from pathlib import Path
import csv

from research.experiments.experiment_config import (
    TRAFFIC_SCENARIOS,
    RANDOM_SEEDS,
)
from research.experiments.run_controller import ControllerExperimentRunner


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ROUTE_DIR = PROJECT_ROOT / "research" / "experiments" / "generated_routes"
RESULTS_DIR = PROJECT_ROOT / "research" / "results"
OUTPUT_FILE = RESULTS_DIR / "baseline_comparison.csv"


CONTROLLERS = [
    "fixed_time",
    "rule_based_adaptive",
]


def run_baseline_experiments():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    total_runs = (
        len(TRAFFIC_SCENARIOS)
        * len(RANDOM_SEEDS)
        * len(CONTROLLERS)
    )

    completed_runs = 0

    print("\n=== FlowSync AI: Baseline Experiments ===")
    print(f"Total expected runs: {total_runs}")
    print()

    for scenario_name, traffic in TRAFFIC_SCENARIOS.items():

        for seed in RANDOM_SEEDS:

            route_file = (
                ROUTE_DIR
                / f"{scenario_name}_seed_{seed}.rou.xml"
            )

            if not route_file.exists():
                raise FileNotFoundError(
                    f"Route file not found: {route_file}"
                )

            for controller_name in CONTROLLERS:

                print(
                    f"Running: "
                    f"scenario={scenario_name}, "
                    f"controller={controller_name}, "
                    f"seed={seed}"
                )

                runner = ControllerExperimentRunner(
                    controller_name=controller_name,
                    route_file=str(route_file),
                    seed=seed,
                )

                result = runner.run()

                row = {
                    "scenario": scenario_name,
                    "controller": controller_name,
                    "seed": seed,

                    "traffic_north_vph": traffic["north"],
                    "traffic_south_vph": traffic["south"],
                    "traffic_east_vph": traffic["east"],
                    "traffic_west_vph": traffic["west"],

                    "scheduled_vehicles":
                        result["scheduled_vehicles"],

                    "completed_vehicles":
                        result["completed_vehicles"],

                    "completion_rate_percent":
                        result["completion_rate_percent"],

                    "average_waiting_time_s":
                        result["average_waiting_time_s"],

                    "average_travel_time_s":
                        result["average_travel_time_s"],

                    "maximum_queue_vehicles":
                        result["maximum_queue_vehicles"],

                    "average_speed_mps":
                        result["average_speed_mps"],

                    "throughput_vph":
                        result["throughput_vph"],

                    "total_stops":
                        result["total_stops"],

                    "average_stops_per_completed_vehicle":
                        result["average_stops_per_completed_vehicle"],

                    "simulation_time_s":
                        result["simulation_time_s"],

                    "simulation_steps":
                        result["simulation_steps"],
                }

                results.append(row)

                completed_runs += 1

                print(
                    f"  Completed "
                    f"{completed_runs}/{total_runs}"
                )

    fieldnames = [
        "scenario",
        "controller",
        "seed",

        "traffic_north_vph",
        "traffic_south_vph",
        "traffic_east_vph",
        "traffic_west_vph",

        "scheduled_vehicles",
        "completed_vehicles",
        "completion_rate_percent",

        "average_waiting_time_s",
        "average_travel_time_s",
        "maximum_queue_vehicles",
        "average_speed_mps",
        "throughput_vph",

        "total_stops",
        "average_stops_per_completed_vehicle",

        "simulation_time_s",
        "simulation_steps",
    ]

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(results)

    print()
    print("=== BASELINE EXPERIMENT COMPLETE ===")
    print(f"Expected runs: {total_runs}")
    print(f"Completed runs: {completed_runs}")
    print(f"Output file: {OUTPUT_FILE}")

    if completed_runs == total_runs:
        print("STATUS: PASS")
    else:
        print("STATUS: FAIL")


if __name__ == "__main__":
    run_baseline_experiments()