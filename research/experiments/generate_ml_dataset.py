"""
FlowSync AI - Full ML Dataset Generator

Dataset design:
- 5 traffic scenarios
- 5 random seeds per scenario
- 20 decision states per scenario/seed
- 11 candidate green durations per state

Total:
- 25 scenario-seed episodes
- 500 ML dataset rows
- 5,500 candidate evaluations

Each candidate green duration is evaluated from the
identical saved SUMO traffic state.

After candidate evaluation, the original decision
state is restored so that the main simulation
trajectory remains unchanged.
"""

import csv
import os
import tempfile

import traci
import sumolib

from research.experiments.ml_features import (
    TrafficFeatureExtractor,
)


# ============================================================
# CANDIDATE GREEN TIMES
# ============================================================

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


# ============================================================
# CANDIDATE EVALUATION
# ============================================================

LOOKAHEAD_SECONDS = 90


# ============================================================
# OBJECTIVE FUNCTION
# ============================================================

# J = ALPHA * waiting_vehicle_seconds
#   + BETA  * maximum_queue
#   + GAMMA * total_stops
#
# Lower J is better.

ALPHA = 1.0
BETA = 2.0
GAMMA = 0.5


QUEUE_SPEED_THRESHOLD = 0.1


# ============================================================
# DATASET SETTINGS
# ============================================================

WARMUP_TIME = 60

MIN_STATE_INTERVAL = 15

DECISION_STATES_PER_EPISODE = 20

SIMULATION_END = 600


# ============================================================
# SCENARIOS
# ============================================================

TRAFFIC_SCENARIOS = {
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


RANDOM_SEEDS = [
    1,
    2,
    3,
    4,
    5,
]


# ============================================================
# PROJECT PATHS
# ============================================================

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


GENERATED_ROUTES_DIR = os.path.join(
    PROJECT_ROOT,
    "research",
    "experiments",
    "generated_routes",
)


OUTPUT_FILE = os.path.join(
    PROJECT_ROOT,
    "research",
    "results",
    "ml_dataset.csv",
)


TRAFFIC_LIGHT_ID = "center"


# ============================================================
# QUEUE CALCULATION
# ============================================================

def get_queue():
    """
    Count stopped vehicles in the current SUMO state.
    """

    queue = 0

    for vehicle_id in traci.vehicle.getIDList():

        if (
            traci.vehicle.getSpeed(vehicle_id)
            < QUEUE_SPEED_THRESHOLD
        ):
            queue += 1

    return queue


# ============================================================
# ROUTE FILE
# ============================================================

def get_route_file(
    scenario,
    seed,
):
    """
    Return the generated route-file path for a
    scenario and random seed.
    """

    filename = (
        f"{scenario}_seed_{seed}.rou.xml"
    )

    return os.path.join(
        GENERATED_ROUTES_DIR,
        filename,
    )


# ============================================================
# CANDIDATE EVALUATION
# ============================================================

def evaluate_candidate(
    state_file,
    green_time,
):
    """
    Evaluate one candidate green duration.

    Every candidate starts from the exact same
    saved SUMO traffic state.
    """

    # --------------------------------------------------------
    # Restore identical starting state.
    # --------------------------------------------------------

    traci.simulation.loadState(
        state_file
    )

    current_phase = traci.trafficlight.getPhase(
        TRAFFIC_LIGHT_ID
    )

    if current_phase not in (0, 2):
        raise RuntimeError(
            "Candidate state is not a green phase."
        )

    # --------------------------------------------------------
    # Apply candidate green duration.
    # --------------------------------------------------------

    traci.trafficlight.setPhaseDuration(
        TRAFFIC_LIGHT_ID,
        green_time,
    )

    # --------------------------------------------------------
    # Initialize metrics.
    # --------------------------------------------------------

    maximum_queue = get_queue()

    waiting_vehicle_seconds = 0.0

    total_stops = 0

    previous_speeds = {}

    for vehicle_id in traci.vehicle.getIDList():

        previous_speeds[vehicle_id] = (
            traci.vehicle.getSpeed(
                vehicle_id
            )
        )

    start_time = traci.simulation.getTime()

    # --------------------------------------------------------
    # Run candidate simulation.
    # --------------------------------------------------------

    while (
        traci.simulation.getTime()
        < start_time + LOOKAHEAD_SECONDS
    ):

        traci.simulationStep()

        current_queue = 0

        for vehicle_id in traci.vehicle.getIDList():

            speed = traci.vehicle.getSpeed(
                vehicle_id
            )

            # Count waiting vehicle-seconds.
            if speed < QUEUE_SPEED_THRESHOLD:

                waiting_vehicle_seconds += 1.0

                current_queue += 1

            previous_speed = previous_speeds.get(
                vehicle_id
            )

            # Detect moving -> stopped transition.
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

    # --------------------------------------------------------
    # Composite objective.
    # --------------------------------------------------------

    objective = (
        ALPHA * waiting_vehicle_seconds
        + BETA * maximum_queue
        + GAMMA * total_stops
    )

    return {
        "green_time": green_time,

        "waiting_vehicle_seconds":
            waiting_vehicle_seconds,

        "maximum_queue":
            maximum_queue,

        "total_stops":
            total_stops,

        "objective":
            objective,
    }


# ============================================================
# GENERATE ONE EPISODE
# ============================================================

def generate_episode(
    scenario,
    seed,
    state_file,
    dataset_writer,
):
    """
    Generate ML dataset rows for one
    scenario-seed combination.
    """

    route_file = get_route_file(
        scenario,
        seed,
    )

    if not os.path.exists(route_file):

        raise FileNotFoundError(
            f"Route file not found: {route_file}"
        )

    command = [
        SUMO_BINARY,

        "-c",
        SUMO_CONFIG,

        "--route-files",
        route_file,

        "--seed",
        str(seed),

        "--begin",
        "0",

        "--end",
        str(SIMULATION_END),

        "--no-step-log",
        "true",

        "--duration-log.disable",
        "true",

        "--time-to-teleport",
        "-1",
    ]

    print()
    print(
        "--------------------------------------------------"
    )
    print(
        f"Scenario: {scenario} | Seed: {seed}"
    )
    print(
        "--------------------------------------------------"
    )

    extractor = TrafficFeatureExtractor(
        TRAFFIC_LIGHT_ID
    )

    traci.start(command)

    try:

        decision_states_collected = 0

        last_decision_time = (
            -MIN_STATE_INTERVAL
        )

        while (
            traci.simulation.getTime()
            < SIMULATION_END
            and decision_states_collected
            < DECISION_STATES_PER_EPISODE
        ):

            current_time = (
                traci.simulation.getTime()
            )

            current_phase = (
                traci.trafficlight.getPhase(
                    TRAFFIC_LIGHT_ID
                )
            )

            # ------------------------------------------------
            # Collect decision state.
            # ------------------------------------------------

            if (
                current_phase in (0, 2)
                and current_time >= WARMUP_TIME
                and (
                    current_time
                    - last_decision_time
                    >= MIN_STATE_INTERVAL
                )
            ):

                # --------------------------------------------
                # Extract traffic features.
                # --------------------------------------------

                features = extractor.extract()

                decision_time = (
                    traci.simulation.getTime()
                )

                # --------------------------------------------
                # Save exact traffic state.
                # --------------------------------------------

                traci.simulation.saveState(
                    state_file
                )

                candidate_results = []

                # --------------------------------------------
                # Evaluate all candidate green durations.
                # --------------------------------------------

                for green_time in CANDIDATE_GREEN_TIMES:

                    result = evaluate_candidate(
                        state_file,
                        green_time,
                    )

                    candidate_results.append(
                        result
                    )

                # --------------------------------------------
                # Select best candidate.
                # --------------------------------------------

                best = min(
                    candidate_results,
                    key=lambda item: item["objective"],
                )

                # --------------------------------------------
                # Restore original decision state.
                #
                # Candidate evaluation advances SUMO by
                # LOOKAHEAD_SECONDS, so this restoration
                # is required to keep the main trajectory
                # continuous.
                # --------------------------------------------

                traci.simulation.loadState(
                    state_file
                )

                # --------------------------------------------
                # Write dataset row.
                # --------------------------------------------

                row = {
                    "scenario": scenario,

                    "seed": seed,

                    "decision_time": decision_time,

                    **features,

                    "optimal_green_time":
                        best["green_time"],

                    "target_objective":
                        best["objective"],
                }

                dataset_writer.writerow(
                    row
                )

                decision_states_collected += 1

                last_decision_time = (
                    decision_time
                )

                print(
                    f"State "
                    f"{decision_states_collected}/"
                    f"{DECISION_STATES_PER_EPISODE} | "
                    f"time={decision_time:.0f}s | "
                    f"phase={current_phase} | "
                    f"NS queue="
                    f"{features['ns_queue']} | "
                    f"EW queue="
                    f"{features['ew_queue']} | "
                    f"target="
                    f"{best['green_time']:.0f}s | "
                    f"J="
                    f"{best['objective']:.1f}"
                )

            # ------------------------------------------------
            # Continue the main traffic trajectory.
            # ------------------------------------------------

            traci.simulationStep()

        # ----------------------------------------------------
        # Episode validation.
        # ----------------------------------------------------

        if (
            decision_states_collected
            != DECISION_STATES_PER_EPISODE
        ):

            raise RuntimeError(
                f"Only "
                f"{decision_states_collected}/"
                f"{DECISION_STATES_PER_EPISODE} "
                f"decision states collected for "
                f"{scenario}, seed {seed}."
            )

        print(
            f"Episode complete: "
            f"{decision_states_collected} states"
        )

    finally:

        traci.close()

        print(
            f"SUMO closed: "
            f"{scenario}, seed {seed}"
        )


# ============================================================
# MAIN
# ============================================================

def main():

    # --------------------------------------------------------
    # Expected dataset size.
    # --------------------------------------------------------

    number_of_scenarios = (
        len(TRAFFIC_SCENARIOS)
    )

    number_of_seeds = (
        len(RANDOM_SEEDS)
    )

    expected_episodes = (
        number_of_scenarios
        * number_of_seeds
    )

    expected_rows = (
        expected_episodes
        * DECISION_STATES_PER_EPISODE
    )

    expected_evaluations = (
        expected_rows
        * len(CANDIDATE_GREEN_TIMES)
    )

    # --------------------------------------------------------
    # Temporary SUMO state file.
    # --------------------------------------------------------

    state_file = os.path.join(
        tempfile.gettempdir(),
        "flowsync_ml_dataset_state.xml",
    )

    # --------------------------------------------------------
    # Output fields.
    # --------------------------------------------------------

    fieldnames = [
        "scenario",
        "seed",
        "decision_time",

        "ns_queue",
        "ew_queue",

        "ns_approaching",
        "ew_approaching",

        "ns_demand",
        "ew_demand",

        "current_phase",
        "current_phase_remaining_s",

        "total_queue",
        "queue_difference",
        "demand_ratio",

        "optimal_green_time",
        "target_objective",
    ]

    # --------------------------------------------------------
    # Console header.
    # --------------------------------------------------------

    print()
    print(
        "=================================================="
    )
    print(
        "FlowSync AI - Full ML Dataset Generator"
    )
    print(
        "=================================================="
    )
    print()

    print(
        f"Scenarios: {number_of_scenarios}"
    )

    print(
        f"Seeds per scenario: {number_of_seeds}"
    )

    print(
        f"Episodes: {expected_episodes}"
    )

    print(
        f"Decision states per episode: "
        f"{DECISION_STATES_PER_EPISODE}"
    )

    print(
        f"Expected dataset rows: "
        f"{expected_rows}"
    )

    print(
        f"Candidate green times: "
        f"{len(CANDIDATE_GREEN_TIMES)}"
    )

    print(
        f"Expected candidate evaluations: "
        f"{expected_evaluations}"
    )

    print(
        f"Warm-up: {WARMUP_TIME}s"
    )

    print(
        f"Minimum state interval: "
        f"{MIN_STATE_INTERVAL}s"
    )

    print(
        f"Candidate lookahead: "
        f"{LOOKAHEAD_SECONDS}s"
    )

    print(
        f"Simulation horizon: "
        f"{SIMULATION_END}s"
    )

    print()

    # --------------------------------------------------------
    # Create output directory.
    # --------------------------------------------------------

    os.makedirs(
        os.path.dirname(OUTPUT_FILE),
        exist_ok=True,
    )

    total_rows = 0

    try:

        # ----------------------------------------------------
        # Open combined dataset.
        # ----------------------------------------------------

        with open(
            OUTPUT_FILE,
            "w",
            newline="",
            encoding="utf-8",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
            )

            writer.writeheader()

            # ================================================
            # LOOP THROUGH SCENARIOS
            # ================================================

            for scenario in TRAFFIC_SCENARIOS:

                # ============================================
                # LOOP THROUGH RANDOM SEEDS
                # ============================================

                for seed in RANDOM_SEEDS:

                    rows_before_episode = total_rows

                    generate_episode(
                        scenario,
                        seed,
                        state_file,
                        writer,
                    )

                    total_rows += (
                        DECISION_STATES_PER_EPISODE
                    )

                    episode_rows = (
                        total_rows
                        - rows_before_episode
                    )

                    print(
                        f"Rows added: "
                        f"{episode_rows}"
                    )

                    print(
                        f"Total rows: "
                        f"{total_rows}/"
                        f"{expected_rows}"
                    )

        # ----------------------------------------------------
        # Final validation.
        # ----------------------------------------------------

        print()
        print(
            "=================================================="
        )
        print(
            "DATASET GENERATION COMPLETE"
        )
        print(
            "=================================================="
        )

        print(
            f"Expected rows: "
            f"{expected_rows}"
        )

        print(
            f"Actual rows: "
            f"{total_rows}"
        )

        print(
            f"Expected candidate evaluations: "
            f"{expected_evaluations}"
        )

        print(
            f"Output: {OUTPUT_FILE}"
        )

        print()

        if total_rows == expected_rows:

            print(
                "FULL ML DATASET: PASS"
            )

        else:

            print(
                "FULL ML DATASET: FAIL"
            )

            raise RuntimeError(
                "Generated row count does not "
                "match expected row count."
            )

    finally:

        if os.path.exists(state_file):

            os.remove(
                state_file
            )

        print(
            "Temporary SUMO state removed."
        )


if __name__ == "__main__":
    main()