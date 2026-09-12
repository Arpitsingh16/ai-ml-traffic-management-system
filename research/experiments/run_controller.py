"""
FlowSync AI - Controller Experiment Runner

Runs one traffic-signal controller on one generated
SUMO traffic scenario and records standardized metrics.

Supported controllers:
    1. fixed_time
    2. rule_based_adaptive
    3. decision_tree
    4. random_forest
    5. xgboost
"""

import os
import sys
import xml.etree.ElementTree as ET

import traci
import sumolib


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

from research.config import (
    SUMO_CONFIG,
    TRAFFIC_LIGHT_ID,
    QUEUE_SPEED_THRESHOLD,
    SIMULATION_END,
)

from research.experiments.metrics import MetricsCollector

from research.experiments.controllers import (
    FixedTimeController,
    RuleBasedAdaptiveController,
)

from research.experiments.ml_controllers import (
    DecisionTreeController,
    RandomForestController,
    XGBoostController,
)


# -------------------------------------------------------------------
# SUMO executable
# -------------------------------------------------------------------

SUMO_BINARY = sumolib.checkBinary("sumo")


# -------------------------------------------------------------------
# Controller factory
# -------------------------------------------------------------------

def create_controller(controller_name):
    """
    Create a controller from its registered name.

    Supported controllers:
        fixed_time
        rule_based_adaptive
        decision_tree
        random_forest
        xgboost
    """

    if controller_name == "fixed_time":
        return FixedTimeController(
            TRAFFIC_LIGHT_ID
        )

    if controller_name == "rule_based_adaptive":
        return RuleBasedAdaptiveController(
            TRAFFIC_LIGHT_ID
        )

    if controller_name == "decision_tree":
        return DecisionTreeController(
            TRAFFIC_LIGHT_ID
        )

    if controller_name == "random_forest":
        return RandomForestController(
            TRAFFIC_LIGHT_ID
        )

    if controller_name == "xgboost":
        return XGBoostController(
            TRAFFIC_LIGHT_ID
        )

    raise ValueError(
        f"Unknown controller: {controller_name}"
    )


# -------------------------------------------------------------------
# Controller Experiment Runner
# -------------------------------------------------------------------

class ControllerExperimentRunner:
    """
    Runs one traffic-signal controller on one SUMO
    route file and records standardized metrics.
    """

    def __init__(
        self,
        route_file,
        controller_name,
        seed=1,
        simulation_end=SIMULATION_END,
    ):

        self.route_file = os.path.abspath(
            route_file
        )

        self.controller_name = controller_name

        self.seed = seed

        self.simulation_end = simulation_end

        # -----------------------------------------------------------
        # Create controller
        # -----------------------------------------------------------

        self.controller = create_controller(
            controller_name
        )

        # -----------------------------------------------------------
        # Count scheduled vehicles
        # -----------------------------------------------------------

        self.scheduled_vehicles = (
            self.count_scheduled_vehicles()
        )

        # -----------------------------------------------------------
        # Metrics collector
        # -----------------------------------------------------------

        self.metrics = MetricsCollector(
            scheduled_vehicles=self.scheduled_vehicles
        )

        self.simulation_steps = 0

    # ---------------------------------------------------------------
    # Count scheduled vehicles
    # ---------------------------------------------------------------

    def count_scheduled_vehicles(self):
        """
        Count all vehicle elements in the generated
        SUMO route file.
        """

        tree = ET.parse(
            self.route_file
        )

        root = tree.getroot()

        return len(
            root.findall("vehicle")
        )

    # ---------------------------------------------------------------
    # Start SUMO
    # ---------------------------------------------------------------

    def start(self):
        """
        Start SUMO with the selected route file.
        """

        command = [
            SUMO_BINARY,

            "-c",
            os.path.abspath(
                SUMO_CONFIG
            ),

            "--route-files",
            self.route_file,

            "--seed",
            str(self.seed),

            "--begin",
            "0",

            "--end",
            str(self.simulation_end),

            "--no-step-log",
            "true",

            "--duration-log.disable",
            "true",

            "--time-to-teleport",
            "-1",
        ]

        print()
        print(
            "=" * 60
        )

        print(
            "FlowSync AI - Controller Experiment"
        )

        print(
            "=" * 60
        )

        print(
            f"Controller          : "
            f"{self.controller_name}"
        )

        print(
            f"SUMO executable     : "
            f"{SUMO_BINARY}"
        )

        print(
            f"Route file          : "
            f"{self.route_file}"
        )

        print(
            f"Random seed         : "
            f"{self.seed}"
        )

        print(
            f"Scheduled vehicles  : "
            f"{self.scheduled_vehicles}"
        )

        print(
            f"Simulation horizon : "
            f"{self.simulation_end} s"
        )

        print(
            "-" * 60
        )

        traci.start(command)

        print(
            "SUMO started."
        )

    # ---------------------------------------------------------------
    # Collect metrics for one simulation step
    # ---------------------------------------------------------------

    def collect_step(self):
        """
        Collect vehicle and queue information for
        the current simulation step.
        """

        current_time = (
            traci.simulation.getTime()
        )

        # -----------------------------------------------------------
        # Departures and arrivals
        # -----------------------------------------------------------

        departed_ids = (
            traci.simulation.getDepartedIDList()
        )

        arrived_ids = (
            traci.simulation.getArrivedIDList()
        )

        self.metrics.record_departures(
            departed_ids,
            current_time,
        )

        self.metrics.record_arrivals(
            arrived_ids,
            current_time,
        )

        # -----------------------------------------------------------
        # Current vehicle state
        # -----------------------------------------------------------

        vehicle_ids = (
            traci.vehicle.getIDList()
        )

        speeds = []

        cumulative_waiting_times = []

        for vehicle_id in vehicle_ids:

            speed = traci.vehicle.getSpeed(
                vehicle_id
            )

            waiting_time = (
                traci.vehicle.getAccumulatedWaitingTime(
                    vehicle_id
                )
            )

            speeds.append(
                speed
            )

            cumulative_waiting_times.append(
                waiting_time
            )

        self.metrics.record_vehicle_state(
            vehicle_ids,
            speeds,
            cumulative_waiting_times,
        )

        # -----------------------------------------------------------
        # Queue measurement
        # -----------------------------------------------------------

        queue_count = 0

        for speed in speeds:

            if speed < QUEUE_SPEED_THRESHOLD:
                queue_count += 1

        self.metrics.record_queue(
            queue_count
        )

    # ---------------------------------------------------------------
    # Run experiment
    # ---------------------------------------------------------------

    def run(self):
        """
        Execute the complete SUMO experiment.
        """

        self.start()

        try:

            # -------------------------------------------------------
            # Initialize controller
            # -------------------------------------------------------

            self.controller.initialize()

            # -------------------------------------------------------
            # Simulation loop
            # -------------------------------------------------------

            while (
                traci.simulation.getTime()
                < self.simulation_end
            ):

                current_time = (
                    traci.simulation.getTime()
                )

                # Controller makes decision before
                # advancing the simulation.
                self.controller.update(
                    current_time
                )

                # Advance SUMO.
                traci.simulationStep()

                # Collect metrics.
                self.collect_step()

                self.simulation_steps += 1

                # ---------------------------------------------------
                # Progress information
                # ---------------------------------------------------

                if (
                    self.simulation_steps % 100
                    == 0
                ):

                    vehicles_in_network = len(
                        traci.vehicle.getIDList()
                    )

                    print(
                        f"Time="
                        f"{traci.simulation.getTime():.0f}s "
                        f"| Vehicles="
                        f"{vehicles_in_network}"
                    )

            # -------------------------------------------------------
            # Calculate final metrics
            # -------------------------------------------------------

            results = (
                self.metrics.calculate_results(
                    simulation_time=self.simulation_end
                )
            )

            results["controller"] = (
                self.controller_name
            )

            results["seed"] = (
                self.seed
            )

            results["simulation_time_s"] = (
                float(self.simulation_end)
            )

            results["simulation_steps"] = (
                self.simulation_steps
            )

            return results

        finally:

            # -------------------------------------------------------
            # Finalize controller
            # -------------------------------------------------------

            self.controller.finalize()

            # -------------------------------------------------------
            # Close SUMO
            # -------------------------------------------------------

            traci.close()

            print(
                "SUMO closed."
            )


# -------------------------------------------------------------------
# Direct test
# -------------------------------------------------------------------

if __name__ == "__main__":

    test_route = os.path.join(
        PROJECT_ROOT,
        "research",
        "experiments",
        "generated_routes",
        "test_seed_1.rou.xml",
    )

    # ---------------------------------------------------------------
    # Change this value to test another controller.
    #
    # Options:
    #   fixed_time
    #   rule_based_adaptive
    #   decision_tree
    #   random_forest
    #   xgboost
    # ---------------------------------------------------------------

    TEST_CONTROLLER = "random_forest"

    runner = ControllerExperimentRunner(
        route_file=test_route,
        controller_name=TEST_CONTROLLER,
        seed=1,
    )

    results = runner.run()

    print()
    print(
        "=" * 60
    )

    print(
        "CONTROLLER RUN RESULTS"
    )

    print(
        "=" * 60
    )

    for key, value in results.items():

        print(
            f"{key}: {value}"
        )