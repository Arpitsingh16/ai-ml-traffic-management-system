"""
FlowSync AI - Batch Scenario Generator

Generates every configured traffic scenario for every
configured random seed.

Output:
    research/experiments/generated_routes/

Expected:
    5 scenarios × 5 seeds = 25 route files
"""

import os
import sys


# -------------------------------------------------------------------
# Project root
# -------------------------------------------------------------------

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
    )
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# -------------------------------------------------------------------
# Research imports
# -------------------------------------------------------------------

from research.experiments.experiment_config import (
    RANDOM_SEEDS,
    TRAFFIC_SCENARIOS,
)

from research.experiments.scenario_generator import (
    generate_route_file,
)


# -------------------------------------------------------------------
# Output directory
# -------------------------------------------------------------------

OUTPUT_DIR = os.path.join(
    PROJECT_ROOT,
    "research",
    "experiments",
    "generated_routes",
)


# -------------------------------------------------------------------
# Main
# -------------------------------------------------------------------

def main():

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True,
    )

    print()
    print(
        "=== FlowSync AI: Batch Scenario Generation ==="
    )

    print(
        f"Output directory: {OUTPUT_DIR}"
    )

    print(
        f"Number of scenarios: "
        f"{len(TRAFFIC_SCENARIOS)}"
    )

    print(
        f"Number of seeds: "
        f"{len(RANDOM_SEEDS)}"
    )

    expected_files = (
        len(TRAFFIC_SCENARIOS)
        * len(RANDOM_SEEDS)
    )

    print(
        f"Expected route files: "
        f"{expected_files}"
    )

    generated_files = []

    # ---------------------------------------------------------------
    # Generate every scenario × seed combination
    # ---------------------------------------------------------------

    for scenario_name, traffic_rates in (
        TRAFFIC_SCENARIOS.items()
    ):

        print()
        print(
            f"--- Scenario: {scenario_name} ---"
        )

        print(
            f"Traffic rates: {traffic_rates}"
        )

        for seed in RANDOM_SEEDS:

            print(
                f"Generating seed {seed}..."
            )

            output_path = generate_route_file(
                scenario_name=scenario_name,
                traffic_rates=traffic_rates,
                seed=seed,
            )

            generated_files.append(
                output_path
            )

            print(
                f"  Created: "
                f"{os.path.basename(output_path)}"
            )

    # ---------------------------------------------------------------
    # Verification
    # ---------------------------------------------------------------

    print()
    print(
        "=== GENERATION COMPLETE ==="
    )

    print(
        f"Expected files: "
        f"{expected_files}"
    )

    print(
        f"Generated files: "
        f"{len(generated_files)}"
    )

    if len(generated_files) != expected_files:

        print(
            "STATUS: FAIL"
        )

        raise RuntimeError(
            "The number of generated route files "
            "does not match the expected count."
        )

    # ---------------------------------------------------------------
    # Verify files actually exist
    # ---------------------------------------------------------------

    missing_files = []

    for path in generated_files:

        if not os.path.exists(path):

            missing_files.append(path)

    if missing_files:

        print(
            "STATUS: FAIL"
        )

        print(
            "Missing files:"
        )

        for path in missing_files:
            print(path)

        raise RuntimeError(
            "One or more generated route files "
            "could not be found."
        )

    print(
        "All generated files verified."
    )

    print(
        "STATUS: PASS"
    )


# -------------------------------------------------------------------
# Entry point
# -------------------------------------------------------------------

if __name__ == "__main__":
    main()