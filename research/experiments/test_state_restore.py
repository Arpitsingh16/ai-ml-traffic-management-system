"""
Test SUMO saveState/loadState support for ML target generation.
"""

import os
import tempfile

import traci
import sumolib


PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
    )
)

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

    state_file = os.path.join(
        tempfile.gettempdir(),
        "flowsync_test_state.xml",
    )

    command = [
        SUMO_BINARY,
        "-c",
        SUMO_CONFIG,
        "--route-files",
        ROUTE_FILE,
        "--seed",
        "1",
        "--begin",
        "0",
        "--end",
        "600",
        "--no-step-log",
        "true",
        "--duration-log.disable",
        "true",
        "--time-to-teleport",
        "-1",
    ]

    print("Starting SUMO...")
    traci.start(command)

    try:

        # Advance to a non-trivial traffic state.
        for _ in range(100):
            traci.simulationStep()

        time_before_save = traci.simulation.getTime()
        vehicles_before_save = len(
            traci.vehicle.getIDList()
        )

        print(
            f"Before save: "
            f"time={time_before_save:.0f}s, "
            f"vehicles={vehicles_before_save}"
        )

        # Save the complete SUMO state.
        traci.simulation.saveState(state_file)

        # Advance the simulation.
        for _ in range(20):
            traci.simulationStep()

        time_after_advance = traci.simulation.getTime()
        vehicles_after_advance = len(
            traci.vehicle.getIDList()
        )

        print(
            f"After advance: "
            f"time={time_after_advance:.0f}s, "
            f"vehicles={vehicles_after_advance}"
        )

        # Restore the saved state.
        traci.simulation.loadState(state_file)

        time_after_restore = traci.simulation.getTime()
        vehicles_after_restore = len(
            traci.vehicle.getIDList()
        )

        print(
            f"After restore: "
            f"time={time_after_restore:.0f}s, "
            f"vehicles={vehicles_after_restore}"
        )

        # Verify exact restoration.
        if time_after_restore != time_before_save:
            raise AssertionError(
                "Simulation time was not restored correctly."
            )

        if vehicles_after_restore != vehicles_before_save:
            raise AssertionError(
                "Vehicle state was not restored correctly."
            )

        print()
        print("STATE SAVE/RESTORE TEST: PASS")

    finally:

        traci.close()

        if os.path.exists(state_file):
            os.remove(state_file)

        print("SUMO closed.")


if __name__ == "__main__":
    main()