import csv
import os
import shutil
import sys

import traci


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
    MIN_GREEN,
    MAX_GREEN,
    SECONDS_PER_QUEUED_VEHICLE,
    QUEUE_SPEED_THRESHOLD,
    SIMULATION_END,
    RULE_BASED_CONTROLLER,
)


# ============================================================
# Output configuration
# ============================================================

OUTPUT_FILE = os.path.join(
    RESULTS_DIR,
    "rule_based_metrics.csv"
)

TLS_ID = TRAFFIC_LIGHT_ID


# ============================================================
# FlowSync AI rule-based green-time calculation
# ============================================================

def calculate_green_time(queue_pcu):
    """
    FlowSync AI rule-based adaptive green-time rule.

    green_time =
        minimum_green
        + queue_PCU * seconds_per_queued_vehicle

    The result is clamped between the configured
    minimum and maximum green durations.
    """

    duration = (
        MIN_GREEN
        + queue_pcu * SECONDS_PER_QUEUED_VEHICLE
    )

    clamped_duration = max(
        MIN_GREEN,
        min(
            duration,
            MAX_GREEN
        )
    )

    return round(
        clamped_duration,
        1
    )


# ============================================================
# Main simulation
# ============================================================

def main():

    print(
        "=== FlowSync AI: "
        "Rule-Based Adaptive SUMO Test ==="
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
    # Initial phase
    # --------------------------------------------------------

    current_phase = (
        traci.trafficlight.getPhase(
            TLS_ID
        )
    )

    print(
        f"Initial SUMO phase: "
        f"{current_phase}"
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

    # --------------------------------------------------------
    # Phase tracking
    # --------------------------------------------------------

    last_phase = -1

    # ========================================================
    # Simulation loop
    # ========================================================

    while (
        traci.simulation.getMinExpectedNumber() > 0
        and traci.simulation.getTime() < SIMULATION_END
    ):

        # ----------------------------------------------------
        # Current vehicles
        # ----------------------------------------------------

        vehicle_ids = (
            traci.vehicle.getIDList()
        )

        # ----------------------------------------------------
        # Determine queues
        # ----------------------------------------------------

        ns_queue = 0
        ew_queue = 0

        for vehicle_id in vehicle_ids:

            speed = (
                traci.vehicle.getSpeed(
                    vehicle_id
                )
            )

            if speed < QUEUE_SPEED_THRESHOLD:

                lane_id = (
                    traci.vehicle.getLaneID(
                        vehicle_id
                    )
                )

                if lane_id.startswith(
                    "north_to_center"
                ):

                    ns_queue += 1

                elif lane_id.startswith(
                    "south_to_center"
                ):

                    ns_queue += 1

                elif lane_id.startswith(
                    "east_to_center"
                ):

                    ew_queue += 1

                elif lane_id.startswith(
                    "west_to_center"
                ):

                    ew_queue += 1

        # ----------------------------------------------------
        # Read current signal phase
        # ----------------------------------------------------

        current_phase = (
            traci.trafficlight.getPhase(
                TLS_ID
            )
        )

        # Phase mapping:
        #
        # 0 = North/South green
        # 1 = North/South yellow
        # 2 = East/West green
        # 3 = East/West yellow

        if current_phase in (0, 1):

            queue_pcu = ns_queue

        else:

            queue_pcu = ew_queue

        # ----------------------------------------------------
        # Calculate adaptive green time
        # ----------------------------------------------------

        green_time = calculate_green_time(
            queue_pcu
        )

        # ----------------------------------------------------
        # Apply timing only when a new green phase starts
        # ----------------------------------------------------

        if (
            current_phase in (0, 2)
            and current_phase != last_phase
        ):

            traci.trafficlight.setPhaseDuration(
                TLS_ID,
                green_time
            )

            print(
                f"Time="
                f"{traci.simulation.getTime():.1f}s | "
                f"Phase={current_phase} | "
                f"Queue={queue_pcu:.1f} PCU | "
                f"Green={green_time:.1f}s"
            )

        last_phase = current_phase

        # ----------------------------------------------------
        # Current simulation time
        # ----------------------------------------------------

        current_time = (
            traci.simulation.getTime()
        )

        # ----------------------------------------------------
        # Vehicle metrics
        # ----------------------------------------------------

        vehicle_ids = (
            traci.vehicle.getIDList()
        )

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
        # ----------------------------------------------------

        current_queue = (
            ns_queue
            + ew_queue
        )

        max_queue = max(
            max_queue,
            current_queue
        )

        # ----------------------------------------------------
        # Arrived vehicles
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

        # ----------------------------------------------------
        # Advance SUMO
        # ----------------------------------------------------

        traci.simulationStep()

        total_steps += 1

    # ========================================================
    # Calculate metrics
    # ========================================================

    simulation_time = (
        traci.simulation.getTime()
    )

    # --------------------------------------------------------
    # Average waiting time
    # --------------------------------------------------------

    average_wait = (
        sum(completed_waiting)
        / len(completed_waiting)
        if completed_waiting
        else 0.0
    )

    # --------------------------------------------------------
    # Average travel time
    # --------------------------------------------------------

    average_travel = (
        sum(completed_travel)
        / len(completed_travel)
        if completed_travel
        else 0.0
    )

    # --------------------------------------------------------
    # Average speed
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Throughput
    # --------------------------------------------------------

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
        "       RULE-BASED ADAPTIVE RESULTS"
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
            RULE_BASED_CONTROLLER,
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
        "=== RULE-BASED TEST COMPLETE ==="
    )


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    main()