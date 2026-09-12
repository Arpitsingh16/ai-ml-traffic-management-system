"""
FlowSync AI - Common SUMO Experiment Runner

Provides a shared SUMO execution interface for all traffic
signal controllers.

The runner is responsible for:
    1. Starting SUMO.
    2. Loading a selected route file.
    3. Running the simulation for the common horizon.
    4. Recording vehicle departures and arrivals.
    5. Recording standardized traffic metrics.
    6. Closing SUMO safely.

Controller-specific signal logic is intentionally kept
outside this module.
"""

import os
import sys
import xml.etree.ElementTree as ET

import traci
import sumolib


# ------------------------------------------------------------
# Project root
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
# Research configuration
# ------------------------------------------------------------

from research.config import (
    SIMULATION_END,
    TRAFFIC_LIGHT_ID,
    QUEUE_SPEED_THRESHOLD,
)

from research.experiments.metrics import (
    MetricsCollector,
)


# ------------------------------------------------------------
# SUMO paths
# ------------------------------------------------------------

SUMO_BINARY = sumolib.checkBinary("sumo")

SUMO_CONFIG = os.path.join(
    PROJECT_ROOT,
    "research",
    "sumo",
    "flowsync.sumocfg",
)


# ------------------------------------------------------------
# Common SUMO experiment runner
# ------------------------------------------------------------

class SUMOExperimentRunner:
    """
    Common execution environment for controller experiments.
    """

    def __init__(
        self,
        route_file,
        seed=1,
        simulation_end=SIMULATION_END,
    ):
        self.route_file = route_file
        self.seed = seed
        self.simulation_end = simulation_end

        # Count all vehicles scheduled in the route file.
        scheduled_vehicles = (
            self.count_scheduled_vehicles()
        )

        # Use the common standardized metrics collector.
        self.metrics = MetricsCollector(
            scheduled_vehicles=scheduled_vehicles
        )

    # --------------------------------------------------------
    # Count scheduled vehicles
    # --------------------------------------------------------

    def count_scheduled_vehicles(self):
        """
        Count the vehicles defined in the selected SUMO
        route file.

        This allows the experiment to report completion rate
        at the end of the fixed simulation horizon.
        """

        tree = ET.parse(
            self.route_file
        )

        root = tree.getroot()

        vehicles = root.findall(
            "vehicle"
        )

        return len(vehicles)

    # --------------------------------------------------------
    # Start SUMO
    # --------------------------------------------------------

    def start(self):

        sumo_cmd = [
            SUMO_BINARY,
            "-c",
            SUMO_CONFIG,

            # Override the route file from flowsync.sumocfg.
            "--route-files",
            self.route_file,

            # Reproducible simulation seed.
            "--seed",
            str(self.seed),

            # Common simulation horizon.
            "--begin",
            "0",

            "--end",
            str(self.simulation_end),

            # Reduce console output.
            "--no-step-log",
            "true",

            "--duration-log.disable",
            "true",

            # Prevent SUMO from teleporting congested vehicles.
            "--time-to-teleport",
            "-1",
        ]

        print(
            "SUMO executable:",
            SUMO_BINARY,
        )

        print(
            "SUMO config:",
            SUMO_CONFIG,
        )

        print(
            "Route file:",
            self.route_file,
        )

        print(
            "Random seed:",
            self.seed,
        )

        print(
            "Scheduled vehicles:",
            self.metrics.scheduled_vehicles,
        )

        print(
            "Simulation horizon:",
            self.simulation_end,
            "s",
        )

        traci.start(
            sumo_cmd
        )

        print(
            "SUMO started."
        )

    # --------------------------------------------------------
    # Collect one simulation step
    # --------------------------------------------------------

    def collect_step(self):

        current_time = (
            traci.simulation.getTime()
        )

        # ----------------------------------------------------
        # Departures
        # ----------------------------------------------------

        departed_ids = (
            traci.simulation.getDepartedIDList()
        )

        self.metrics.record_departures(
            departed_ids,
            current_time,
        )

        # ----------------------------------------------------
        # Arrivals
        # ----------------------------------------------------

        arrived_ids = (
            traci.simulation.getArrivedIDList()
        )

        self.metrics.record_arrivals(
            arrived_ids,
            current_time,
        )

        # ----------------------------------------------------
        # Current vehicles
        # ----------------------------------------------------

        vehicle_ids = (
            traci.vehicle.getIDList()
        )

        if vehicle_ids:

            speeds = [
                traci.vehicle.getSpeed(
                    vehicle_id
                )
                for vehicle_id in vehicle_ids
            ]

            cumulative_waiting_times = [
                traci.vehicle.getAccumulatedWaitingTime(
                    vehicle_id
                )
                for vehicle_id in vehicle_ids
            ]

            self.metrics.record_vehicle_state(
                vehicle_ids,
                speeds,
                cumulative_waiting_times,
            )

        # ----------------------------------------------------
        # Queue
        # ----------------------------------------------------

        queue_length = 0

        for vehicle_id in vehicle_ids:

            speed = traci.vehicle.getSpeed(
                vehicle_id
            )

            if speed < QUEUE_SPEED_THRESHOLD:

                queue_length += 1

        self.metrics.record_queue(
            queue_length
        )

    # --------------------------------------------------------
    # Run simulation
    # --------------------------------------------------------

    def run(self):

        self.start()

        step_count = 0

        try:

            while (
                traci.simulation.getTime()
                < self.simulation_end
            ):

                # Advance SUMO by one simulation step.
                traci.simulationStep()

                step_count += 1

                # Collect measurements after the step.
                self.collect_step()

                # Progress output every 100 seconds.
                if step_count % 100 == 0:

                    current_time = (
                        traci.simulation.getTime()
                    )

                    vehicle_count = (
                        traci.vehicle.getIDCount()
                    )

                    print(
                        f"Time={current_time:.0f}s | "
                        f"Vehicles in network="
                        f"{vehicle_count}"
                    )

            # ------------------------------------------------
            # Final simulation time
            # ------------------------------------------------

            simulation_time = (
                traci.simulation.getTime()
            )

            # ------------------------------------------------
            # Calculate standardized metrics
            # ------------------------------------------------

            results = (
                self.metrics.calculate_results(
                    simulation_time
                )
            )

            # Add simulation metadata.
            results[
                "simulation_time_s"
            ] = simulation_time

            results[
                "simulation_steps"
            ] = step_count

            return results

        finally:

            traci.close()

            print(
                "SUMO closed."
            )


# ------------------------------------------------------------
# Direct test
# ------------------------------------------------------------

if __name__ == "__main__":

    route_file = os.path.join(
        PROJECT_ROOT,
        "research",
        "experiments",
        "generated_routes",
        "test_seed_1.rou.xml",
    )

    print(
        "=== FlowSync AI: Common Runner Test ==="
    )

    runner = SUMOExperimentRunner(
        route_file=route_file,
        seed=1,
    )

    results = runner.run()

    print()

    print(
        "=========================================="
    )

    print(
        "          COMMON RUNNER RESULTS"
    )

    print(
        "=========================================="
    )

    for key, value in results.items():

        print(
            f"{key}: {value}"
        )

    print(
        "=========================================="
    )

    print()

    print(
        "=== COMMON RUNNER TEST PASSED ==="
    )