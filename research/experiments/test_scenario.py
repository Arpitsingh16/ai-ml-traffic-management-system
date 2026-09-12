"""
FlowSync AI - Generated Scenario SUMO Test

Verifies that a generated route file can be loaded and
simulated successfully by SUMO.
"""

import os
import sys

import traci
import sumolib


# ------------------------------------------------------------
# Project paths
# ------------------------------------------------------------

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
    )
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ------------------------------------------------------------
# Files
# ------------------------------------------------------------

SUMO_BINARY = sumolib.checkBinary("sumo")

SUMO_CONFIG = os.path.join(
    PROJECT_ROOT,
    "research",
    "sumo",
    "flowsync.sumocfg",
)

ROUTE_FILE = os.path.join(
    PROJECT_ROOT,
    "research",
    "experiments",
    "generated_routes",
    "test_seed_1.rou.xml",
)


def main():

    print("=== FlowSync AI: Generated Scenario Test ===")
    print(f"SUMO executable: {SUMO_BINARY}")
    print(f"SUMO config: {SUMO_CONFIG}")
    print(f"Route file: {ROUTE_FILE}")

    if not os.path.exists(ROUTE_FILE):
        raise FileNotFoundError(
            f"Route file not found: {ROUTE_FILE}"
        )

    # --------------------------------------------------------
    # Start SUMO
    # --------------------------------------------------------

    sumo_cmd = [
        SUMO_BINARY,
        "-c",
        SUMO_CONFIG,
        "--route-files",
        ROUTE_FILE,
        "--seed",
        "1",
        "--no-step-log",
        "true",
        "--duration-log.disable",
        "true",
    ]

    traci.start(sumo_cmd)

    print("SUMO started.")

    # --------------------------------------------------------
    # Run simulation
    # --------------------------------------------------------

    step = 0

    while traci.simulation.getTime() < 600:

        traci.simulationStep()

        step += 1

        if step % 100 == 0:
            current_time = traci.simulation.getTime()
            vehicles = traci.vehicle.getIDCount()

            print(
                f"Time={current_time:.0f}s | "
                f"Vehicles in network={vehicles}"
            )

    # --------------------------------------------------------
    # Final checks
    # --------------------------------------------------------

    simulation_time = traci.simulation.getTime()
    remaining = traci.vehicle.getIDCount()

    print()
    print("==========================================")
    print("       GENERATED SCENARIO RESULTS")
    print("==========================================")
    print(f"Simulation time: {simulation_time:.1f} s")
    print(f"Simulation steps: {step}")
    print(f"Vehicles remaining: {remaining}")
    print("==========================================")

    traci.close()

    print()
    print("SUMO closed.")
    print("=== GENERATED SCENARIO TEST PASSED ===")


if __name__ == "__main__":
    main()