"""
FlowSync AI - Traffic Signal Controllers

Contains the controller implementations used by the
research experiment framework.

Controllers:
1. Fixed-Time
2. Rule-Based Adaptive
"""

import traci

from research.config import (
    FIXED_NS_GREEN,
    FIXED_EW_GREEN,
    YELLOW_DURATION,
    MIN_GREEN,
    MAX_GREEN,
    SECONDS_PER_QUEUED_VEHICLE,
    QUEUE_SPEED_THRESHOLD,
)

from research.experiments.controller_base import BaseController


class FixedTimeController(BaseController):
    """
    Fixed-time traffic signal controller.

    North/South green:
        FIXED_NS_GREEN seconds

    East/West green:
        FIXED_EW_GREEN seconds

    Yellow:
        YELLOW_DURATION seconds
    """

    name = "fixed_time"

    def initialize(self):
        """
        Install the fixed-time signal program.
        """

        logic = traci.trafficlight.Logic(
            programID="fixed30",
            type=0,
            currentPhaseIndex=0,
            phases=[
                traci.trafficlight.Phase(
                    duration=FIXED_NS_GREEN,
                    state="GGggrrrrGGggrrrr",
                ),
                traci.trafficlight.Phase(
                    duration=YELLOW_DURATION,
                    state="yyyyrrrryyyyrrrr",
                ),
                traci.trafficlight.Phase(
                    duration=FIXED_EW_GREEN,
                    state="rrrrGGggrrrrGGgg",
                ),
                traci.trafficlight.Phase(
                    duration=YELLOW_DURATION,
                    state="rrrryyyyrrrryyyy",
                ),
            ],
        )

        traci.trafficlight.setProgramLogic(
            self.traffic_light_id,
            logic,
        )

        traci.trafficlight.setProgram(
            self.traffic_light_id,
            "fixed30",
        )

    def update(self, simulation_time):
        """
        Fixed-time controller requires no per-step adaptation.
        """
        pass

    def finalize(self):
        """
        Nothing specific is required at the end.
        """
        pass


class RuleBasedAdaptiveController(BaseController):
    """
    Rule-based adaptive traffic signal controller.

    Green time is calculated from the current queue:

        green_time =
            MIN_GREEN +
            queue * SECONDS_PER_QUEUED_VEHICLE

    The result is constrained between MIN_GREEN
    and MAX_GREEN.
    """

    name = "rule_based_adaptive"

    def __init__(self, traffic_light_id):
        super().__init__(traffic_light_id)

        self.previous_phase = None
        self.current_green_duration = None

    def initialize(self):
        """
        Start with the existing SUMO signal program.
        """

        self.previous_phase = None
        self.current_green_duration = None

    def get_phase_queue(self, phase_index):
        """
        Calculate the queue for the traffic movements
        controlled by the current phase.

        Queue definition:
            vehicle speed < QUEUE_SPEED_THRESHOLD
        """

        vehicle_ids = traci.vehicle.getIDList()

        queue = 0

        for vehicle_id in vehicle_ids:

            speed = traci.vehicle.getSpeed(vehicle_id)

            if speed >= QUEUE_SPEED_THRESHOLD:
                continue

            lane_id = traci.vehicle.getLaneID(vehicle_id)

            if phase_index in (0, 1):
                # North/South phase
                if (
                    lane_id.startswith("north_to_center")
                    or lane_id.startswith("south_to_center")
                ):
                    queue += 1

            elif phase_index in (2, 3):
                # East/West phase
                if (
                    lane_id.startswith("east_to_center")
                    or lane_id.startswith("west_to_center")
                ):
                    queue += 1

        return queue

    def calculate_green_duration(self, queue):
        """
        Calculate adaptive green duration from queue size.
        """

        green_duration = (
            MIN_GREEN
            + queue * SECONDS_PER_QUEUED_VEHICLE
        )

        green_duration = max(
            MIN_GREEN,
            green_duration,
        )

        green_duration = min(
            MAX_GREEN,
            green_duration,
        )

        return green_duration

    def update(self, simulation_time):
        """
        Update signal timing when a new phase begins.

        Important:
        We only set the phase duration once when entering
        a new green phase. Repeatedly resetting the duration
        every simulation step would prevent the phase from
        progressing normally.
        """

        current_phase = traci.trafficlight.getPhase(
            self.traffic_light_id
        )

        # Only act when the phase changes.
        if current_phase == self.previous_phase:
            return

        self.previous_phase = current_phase

        # Phase 0 = North/South green
        # Phase 2 = East/West green
        if current_phase not in (0, 2):
            return

        queue = self.get_phase_queue(current_phase)

        green_duration = self.calculate_green_duration(queue)

        traci.trafficlight.setPhaseDuration(
            self.traffic_light_id,
            green_duration,
        )

        self.current_green_duration = green_duration

    def finalize(self):
        """
        Nothing specific is required at the end.
        """
        pass