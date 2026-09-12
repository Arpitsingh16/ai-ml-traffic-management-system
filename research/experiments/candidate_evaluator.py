"""
FlowSync AI - Candidate Green-Time Evaluator

Evaluates candidate green durations from the same SUMO
traffic state for ML target generation.

This version measures waiting directly as stopped-vehicle
seconds during the look-ahead period.
"""

import os
import tempfile

import traci
import sumolib


CANDIDATE_GREEN_TIMES = [
    10.0,
    15.0,
    20.0,
    25.0,
    30.0,
    35.0,
    40.0,
    45.0,
    50.0,
    55.0,
    60.0,
]

LOOKAHEAD_SECONDS = 90

ALPHA = 1.0
BETA = 2.0
GAMMA = 0.5

QUEUE_SPEED_THRESHOLD = 0.1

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

TRAFFIC_LIGHT_ID = "center"


def get_queue():
    """
    Return the number of currently stopped vehicles.
    """

    queue = 0

    for vehicle_id in traci.vehicle.getIDList():

        speed = traci.vehicle.getSpeed(
            vehicle_id
        )

        if speed < QUEUE_SPEED_THRESHOLD:
            queue += 1

    return queue


def evaluate_candidate(
    state_file,
    green_time,
):
    """
    Restore the same SUMO state and evaluate one
    candidate green duration.
    """

    traci.simulation.loadState(
        state_file
    )

    current_phase = traci.trafficlight.getPhase(
        TRAFFIC_LIGHT_ID
    )

    if current_phase not in (0, 2):
        raise RuntimeError(
            "Candidate evaluation requires a green phase."
        )

    # Set the candidate green duration.
    traci.trafficlight.setPhaseDuration(
        TRAFFIC_LIGHT_ID,
        green_time,
    )

    maximum_queue = get_queue()

    accumulated_waiting = 0.0

    total_stops = 0

    previous_speeds = {}

    for vehicle_id in traci.vehicle.getIDList():

        previous_speeds[vehicle_id] = (
            traci.vehicle.getSpeed(vehicle_id)
        )

    start_time = traci.simulation.getTime()

    while (
        traci.simulation.getTime()
        < start_time + LOOKAHEAD_SECONDS
    ):

        traci.simulationStep()

        vehicle_ids = traci.vehicle.getIDList()

        current_queue = 0

        for vehicle_id in vehicle_ids:

            speed = traci.vehicle.getSpeed(
                vehicle_id
            )

            # Direct stopped-vehicle waiting measure.
            if speed < QUEUE_SPEED_THRESHOLD:
                accumulated_waiting += 1.0

                current_queue += 1

            # Stop detection.
            previous_speed = previous_speeds.get(
                vehicle_id
            )

            if (
                previous_speed is not None
                and previous_speed >= QUEUE_SPEED_THRESHOLD
                and speed < QUEUE_SPEED_THRESHOLD
            ):
                total_stops += 1

            previous_speeds[vehicle_id] = speed

        maximum_queue = max(
            maximum_queue,
            current_queue,
        )

    objective = (
        ALPHA * accumulated_waiting
        + BETA * maximum_queue
        + GAMMA * total_stops
    )

    return {
        "green_time": green_time,
        "waiting_vehicle_seconds":
            accumulated_waiting,
        "maximum_queue":
            maximum_queue,
        "total_stops":
            total_stops,
        "objective":
            objective,
    }


def main():

    state_file = os.path.join(
        tempfile.gettempdir(),
        "flowsync_candidate_state.xml",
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

    print()
    print(
        "=== Candidate Green-Time Evaluation ==="
    )
    print()

    traci.start(command)

    try:

        # Move to a non-trivial traffic state.
        for _ in range(100):
            traci.simulationStep()

        current_phase = traci.trafficlight.getPhase(
            TRAFFIC_LIGHT_ID
        )

        # Wait for a green phase.
        while current_phase not in (0, 2):

            traci.simulationStep()

            current_phase = (
                traci.trafficlight.getPhase(
                    TRAFFIC_LIGHT_ID
                )
            )

        state_time = traci.simulation.getTime()

        print(
            f"Evaluation state: "
            f"time={state_time:.0f}s"
        )

        print(
            f"Current phase: "
            f"{current_phase}"
        )

        print(
            f"Vehicles: "
            f"{len(traci.vehicle.getIDList())}"
        )

        traci.simulation.saveState(
            state_file
        )

        results = []

        for green_time in CANDIDATE_GREEN_TIMES:

            result = evaluate_candidate(
                state_file,
                green_time,
            )

            results.append(result)

            print(
                f"{green_time:5.0f}s | "
                f"wait="
                f"{result['waiting_vehicle_seconds']:7.1f} | "
                f"queue="
                f"{result['maximum_queue']:3d} | "
                f"stops="
                f"{result['total_stops']:3d} | "
                f"J="
                f"{result['objective']:8.2f}"
            )

        best = min(
            results,
            key=lambda item: item["objective"],
        )

        print()
        print(
            f"BEST GREEN TIME: "
            f"{best['green_time']:.0f} seconds"
        )

        print(
            f"BEST OBJECTIVE: "
            f"{best['objective']:.2f}"
        )

        print()
        print(
            "CANDIDATE EVALUATION: PASS"
        )

    finally:

        traci.close()

        if os.path.exists(state_file):
            os.remove(state_file)

        print("SUMO closed.")


if __name__ == "__main__":
    main()