"""
FlowSync AI - ML Traffic State Feature Extraction

Extracts the traffic-state features used by the
machine-learning traffic signal controllers.
"""

import traci

from research.config import QUEUE_SPEED_THRESHOLD


class TrafficFeatureExtractor:
    """
    Extract traffic-state features from the current SUMO state.
    """

    def __init__(self, traffic_light_id):
        self.traffic_light_id = traffic_light_id

    def _classify_vehicle(self, vehicle_id):
        """
        Classify a vehicle according to its incoming approach.

        Returns:
            'north', 'south', 'east', 'west', or None
        """

        lane_id = traci.vehicle.getLaneID(vehicle_id)

        if lane_id.startswith("north_to_center"):
            return "north"

        if lane_id.startswith("south_to_center"):
            return "south"

        if lane_id.startswith("east_to_center"):
            return "east"

        if lane_id.startswith("west_to_center"):
            return "west"

        return None

    def extract(self):
        """
        Extract the current traffic-state feature vector.
        """

        vehicle_ids = traci.vehicle.getIDList()

        queue = {
            "north": 0,
            "south": 0,
            "east": 0,
            "west": 0,
        }

        approaching = {
            "north": 0,
            "south": 0,
            "east": 0,
            "west": 0,
        }

        demand = {
            "north": 0.0,
            "south": 0.0,
            "east": 0.0,
            "west": 0.0,
        }

        for vehicle_id in vehicle_ids:

            direction = self._classify_vehicle(vehicle_id)

            if direction is None:
                continue

            speed = traci.vehicle.getSpeed(vehicle_id)

            demand[direction] += 1.0

            if speed < QUEUE_SPEED_THRESHOLD:
                queue[direction] += 1

            else:
                approaching[direction] += 1

        ns_queue = (
            queue["north"] +
            queue["south"]
        )

        ew_queue = (
            queue["east"] +
            queue["west"]
        )

        ns_approaching = (
            approaching["north"] +
            approaching["south"]
        )

        ew_approaching = (
            approaching["east"] +
            approaching["west"]
        )

        ns_demand = (
            demand["north"] +
            demand["south"]
        )

        ew_demand = (
            demand["east"] +
            demand["west"]
        )

        total_queue = ns_queue + ew_queue
        total_demand = ns_demand + ew_demand

        if total_demand > 0:
            demand_ratio = ns_demand / total_demand
        else:
            demand_ratio = 0.5

        queue_difference = ns_queue - ew_queue

        current_phase = traci.trafficlight.getPhase(
            self.traffic_light_id
        )

        current_phase_time = (
            traci.trafficlight.getNextSwitch(
                self.traffic_light_id
            )
            - traci.simulation.getTime()
        )

        return {
            "ns_queue": ns_queue,
            "ew_queue": ew_queue,

            "ns_approaching": ns_approaching,
            "ew_approaching": ew_approaching,

            "ns_demand": ns_demand,
            "ew_demand": ew_demand,

            "current_phase": current_phase,

            "current_phase_remaining_s": max(
                0.0,
                current_phase_time,
            ),

            "total_queue": total_queue,

            "queue_difference": queue_difference,

            "demand_ratio": demand_ratio,
        }