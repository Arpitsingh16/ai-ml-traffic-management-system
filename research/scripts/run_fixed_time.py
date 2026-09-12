import csv
import os
import shutil
import sys

import traci
from traci import trafficlight


# ============================================================
# Make project root importable
# ============================================================

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
    )
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ============================================================
# Import shared research configuration
# ============================================================

from research.config import (
    SUMO_CONFIG,
    RESULTS_DIR,
    TRAFFIC_LIGHT_ID,
    FIXED_NS_GREEN,
    FIXED_EW_GREEN,
    YELLOW_DURATION,
    SIMULATION_END,
    FIXED_TIME_CONTROLLER,
)


# ============================================================
# Configuration
# ============================================================

OUTPUT_FILE = os.path.join(
    RESULTS_DIR,
    "fixed_time_metrics.csv"
)

TLS_ID = TRAFFIC_LIGHT_ID

NS_GREEN = FIXED_NS_GREEN
NS_YELLOW = YELLOW_DURATION

EW_GREEN = FIXED_EW_GREEN
EW_YELLOW = YELLOW_DURATION


# ============================================================
# Create fixed-time traffic-light program
# ============================================================

def create_fixed_time_program():

    phases = [

        # Phase 0: North/South green
        trafficlight.Phase(
            NS_GREEN,
            "GGggrrrrGGggrrrr"
        ),

        # Phase 1: North/South yellow
        trafficlight.Phase(
            NS_YELLOW,
            "yyyyrrrryyyyrrrr"
        ),

        # Phase 2: East/West green
        trafficlight.Phase(
            EW_GREEN,
            "rrrrGGggrrrrGGgg"
        ),

        # Phase 3: East/West yellow
        trafficlight.Phase(
            EW_YELLOW,
            "rrrryyyyrrrryyyy"
        ),
    ]

    logic = trafficlight.Logic(
        programID="fixed30",
        type=0,
        currentPhaseIndex=0,
        phases=phases,
    )

    traci.trafficlight.setProgramLogic(
        TLS_ID,
        logic
    )


# ============================================================
# Main simulation
# ============================================================

def main():

    print(
        "=== FlowSync AI: Fixed-Time Baseline ==="
    )

    # --------------------------------------------------------
    # Find SUMO
    # --------------------------------------------------------

    sumo_binary = shutil.which("sumo")

    if sumo_binary is None:
        raise RuntimeError(
            "SUMO was not found in PATH."
        )

    print(
        f"SUMO executable: {sumo_binary}"
    )

    # --------------------------------------------------------
    # Create results directory
    # --------------------------------------------------------

    os.makedirs(
        RESULTS_DIR,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Start SUMO
    # --------------------------------------------------------

    traci.start([
        sumo_binary,
        "--no-step-log",
        "-c",
        SUMO_CONFIG,
    ])

    print("SUMO started.")

    # --------------------------------------------------------
    # Install fixed-time program
    # --------------------------------------------------------

    create_fixed_time_program()

    print(
        "Fixed-time program installed."
    )

    print(
        f"NS green: {NS_GREEN:.0f} s"
    )

    print(
        f"EW green: {EW_GREEN:.0f} s"
    )

    print(
        f"Yellow: {NS_YELLOW:.0f} s"
    )

    print(
        f"Evaluation horizon: "
        f"{SIMULATION_END} s"
    )

    # --------------------------------------------------------
    # Verify active program
    # --------------------------------------------------------

    active_program = (
        traci.trafficlight.getProgram(
            TLS_ID
        )
    )

    print(
        f"Active program: "
        f"{active_program}"
    )

    logic = (
        traci.trafficlight.getAllProgramLogics(
            TLS_ID
        )
    )

    for program in logic:

        if program.programID == "fixed30":

            for index, phase in enumerate(
                program.phases
            ):

                print(
                    f"Phase {index}: "
                    f"duration={phase.duration}s, "
                    f"state={phase.state}"
                )

    # --------------------------------------------------------
    # Metrics
    # --------------------------------------------------------

    total_steps = 0
    total_arrived = 0

    departure_times = {}
    waiting_times = {}

    completed_waiting = []
    completed_travel = []

    speed_sum = {}
    speed_samples = {}

    max_queue = 0

    # ========================================================
    # Simulation loop
    # ========================================================

    while (
        traci.simulation.getMinExpectedNumber() > 0
        and traci.simulation.getTime() < SIMULATION_END
    ):

        # ----------------------------------------------------
        # Advance SUMO
        # ----------------------------------------------------

        traci.simulationStep()

        total_steps += 1

        current_time = (
            traci.simulation.getTime()
        )

        # ----------------------------------------------------
        # Get active vehicles
        # ----------------------------------------------------

        vehicle_ids = (
            traci.vehicle.getIDList()
        )

        # ----------------------------------------------------
        # Collect vehicle metrics
        # ----------------------------------------------------

        for vehicle_id in vehicle_ids:

            if vehicle_id not in departure_times:

                departure_times[vehicle_id] = (
                    current_time
                )

            waiting_times[vehicle_id] = (
                traci.vehicle.getAccumulatedWaitingTime(
                    vehicle_id
                )
            )

            speed = (
                traci.vehicle.getSpeed(
                    vehicle_id
                )
            )

            speed_sum[vehicle_id] = (
                speed_sum.get(
                    vehicle_id,
                    0.0
                )
                + speed
            )

            speed_samples[vehicle_id] = (
                speed_samples.get(
                    vehicle_id,
                    0
                )
                + 1
            )

        # ----------------------------------------------------
        # Queue measurement
        #
        # Operational definition:
        # speed < 0.1 m/s
        # ----------------------------------------------------

        current_queue = sum(
            1
            for vehicle_id in vehicle_ids
            if traci.vehicle.getSpeed(
                vehicle_id
            ) < 0.1
        )

        max_queue = max(
            max_queue,
            current_queue
        )

        # ----------------------------------------------------
        # Completed vehicles
        # ----------------------------------------------------

        arrived_ids = (
            traci.simulation.getArrivedIDList()
        )

        for vehicle_id in arrived_ids:

            total_arrived += 1

            if vehicle_id in waiting_times:

                completed_waiting.append(
                    waiting_times[vehicle_id]
                )

            if vehicle_id in departure_times:

                travel_time = (
                    current_time
                    - departure_times[vehicle_id]
                )

                completed_travel.append(
                    travel_time
                )

    # ========================================================
    # Calculate metrics
    # ========================================================

    simulation_time = (
        traci.simulation.getTime()
    )

    average_wait = (
        sum(completed_waiting)
        / len(completed_waiting)
        if completed_waiting
        else 0.0
    )

    average_travel = (
        sum(completed_travel)
        / len(completed_travel)
        if completed_travel
        else 0.0
    )

    vehicle_average_speeds = []

    for vehicle_id in speed_samples:

        vehicle_average_speed = (
            speed_sum[vehicle_id]
            / speed_samples[vehicle_id]
        )

        vehicle_average_speeds.append(
            vehicle_average_speed
        )

    average_speed = (
        sum(vehicle_average_speeds)
        / len(vehicle_average_speeds)
        if vehicle_average_speeds
        else 0.0
    )

    throughput = (
        total_arrived
        / simulation_time
        * 3600
        if simulation_time > 0
        else 0.0
    )

    # ========================================================
    # Results
    # ========================================================

    print()
    print(
        "=========================================="
    )

    print(
        "          FIXED-TIME RESULTS"
    )

    print(
        "=========================================="
    )

    print(
        f"Simulation time: "
        f"{simulation_time:.1f} s"
    )

    print(
        f"Simulation steps: "
        f"{total_steps}"
    )

    print(
        f"Completed vehicles: "
        f"{total_arrived}"
    )

    print(
        f"Average waiting time: "
        f"{average_wait:.3f} s"
    )

    print(
        f"Average travel time: "
        f"{average_travel:.3f} s"
    )

    print(
        f"Maximum queue: "
        f"{max_queue} vehicles"
    )

    print(
        f"Average speed: "
        f"{average_speed:.3f} m/s"
    )

    print(
        f"Throughput: "
        f"{throughput:.3f} vehicles/hour"
    )

    print(
        "=========================================="
    )

    # ========================================================
    # Save results
    # ========================================================

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "controller",
            "simulation_time_s",
            "simulation_steps",
            "completed_vehicles",
            "average_waiting_time_s",
            "average_travel_time_s",
            "maximum_queue_vehicles",
            "average_speed_mps",
            "throughput_vph",
        ])

        writer.writerow([
            FIXED_TIME_CONTROLLER,
            round(
                simulation_time,
                3
            ),
            total_steps,
            total_arrived,
            round(
                average_wait,
                3
            ),
            round(
                average_travel,
                3
            ),
            max_queue,
            round(
                average_speed,
                3
            ),
            round(
                throughput,
                3
            ),
        ])

    # ========================================================
    # Close SUMO
    # ========================================================

    traci.close()

    print()

    print(
        f"Results saved to: "
        f"{OUTPUT_FILE}"
    )

    print("SUMO closed.")

    print(
        "=== FIXED-TIME TEST COMPLETE ==="
    )


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    main()