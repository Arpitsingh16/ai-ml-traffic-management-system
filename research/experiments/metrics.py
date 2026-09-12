"""
FlowSync AI - Experiment Metrics

Collects standardized traffic-performance metrics
for all research controllers.
"""

import math


class MetricsCollector:
    """
    Collects vehicle-level and network-level metrics.

    Metrics:
        - scheduled vehicles
        - completed vehicles
        - completion rate
        - average waiting time
        - average travel time
        - maximum queue
        - average speed
        - throughput
        - total vehicle stops
    """

    def __init__(self, scheduled_vehicles=0):

        self.scheduled_vehicles = (
            scheduled_vehicles
        )

        # -----------------------------------------------------------
        # Vehicle timing
        # -----------------------------------------------------------

        self.departure_times = {}

        self.arrival_times = {}

        self.waiting_times = {}

        # -----------------------------------------------------------
        # Waiting-time tracking
        # -----------------------------------------------------------

        self.previous_waiting_times = {}

        # -----------------------------------------------------------
        # Speed tracking
        # -----------------------------------------------------------

        self.speed_sums = {}

        self.speed_samples = {}

        # -----------------------------------------------------------
        # Queue tracking
        # -----------------------------------------------------------

        self.maximum_queue = 0

        self.queue_history = []

        # -----------------------------------------------------------
        # Stop tracking
        # -----------------------------------------------------------

        self.stop_counts = {}

        self.previous_speeds = {}

        # A vehicle is considered stopped when its speed is
        # below this threshold.
        self.STOP_SPEED_THRESHOLD = 0.1

        # A stop is counted when the vehicle transitions from
        # moving to stopped.
        self.MIN_MOVING_SPEED = 0.1

    # ----------------------------------------------------------------
    # Departures
    # ----------------------------------------------------------------

    def record_departures(
        self,
        vehicle_ids,
        current_time,
    ):
        """
        Record vehicle departure times.
        """

        for vehicle_id in vehicle_ids:

            self.departure_times[
                vehicle_id
            ] = current_time

            self.waiting_times[
                vehicle_id
            ] = 0.0

            self.previous_waiting_times[
                vehicle_id
            ] = 0.0

            self.speed_sums[
                vehicle_id
            ] = 0.0

            self.speed_samples[
                vehicle_id
            ] = 0

            self.stop_counts[
                vehicle_id
            ] = 0

            # New vehicles start without a previous
            # movement state.
            self.previous_speeds[
                vehicle_id
            ] = None

    # ----------------------------------------------------------------
    # Arrivals
    # ----------------------------------------------------------------

    def record_arrivals(
        self,
        vehicle_ids,
        current_time,
    ):
        """
        Record vehicle arrival times and finalize their
        waiting-time measurements.
        """

        for vehicle_id in vehicle_ids:

            if vehicle_id in self.departure_times:

                self.arrival_times[
                    vehicle_id
                ] = current_time

                # Store final cumulative waiting time.
                if vehicle_id not in self.waiting_times:

                    self.waiting_times[
                        vehicle_id
                    ] = self.previous_waiting_times.get(
                        vehicle_id,
                        0.0,
                    )

    # ----------------------------------------------------------------
    # Vehicle state
    # ----------------------------------------------------------------

    def record_vehicle_state(
        self,
        vehicle_ids,
        speeds,
        cumulative_waiting_times,
    ):
        """
        Record speed and cumulative waiting time.

        The SUMO waiting-time value is cumulative, so we
        calculate the increment between consecutive steps.

        Also detects moving -> stopped transitions.
        """

        for (
            vehicle_id,
            speed,
            cumulative_waiting,
        ) in zip(
            vehicle_ids,
            speeds,
            cumulative_waiting_times,
        ):

            # -------------------------------------------------------
            # Speed
            # -------------------------------------------------------

            if vehicle_id not in self.speed_sums:

                self.speed_sums[
                    vehicle_id
                ] = 0.0

                self.speed_samples[
                    vehicle_id
                ] = 0

            self.speed_sums[
                vehicle_id
            ] += speed

            self.speed_samples[
                vehicle_id
            ] += 1

            # -------------------------------------------------------
            # Waiting time
            # -------------------------------------------------------

            previous_waiting = (
                self.previous_waiting_times.get(
                    vehicle_id,
                    0.0,
                )
            )

            waiting_increment = (
                cumulative_waiting
                - previous_waiting
            )

            # Protect against numerical anomalies.
            if waiting_increment < 0:

                waiting_increment = 0.0

            self.waiting_times[
                vehicle_id
            ] = (
                self.waiting_times.get(
                    vehicle_id,
                    0.0,
                )
                + waiting_increment
            )

            self.previous_waiting_times[
                vehicle_id
            ] = cumulative_waiting

            # -------------------------------------------------------
            # Stop detection
            # -------------------------------------------------------

            previous_speed = (
                self.previous_speeds.get(
                    vehicle_id
                )
            )

            currently_stopped = (
                speed < self.STOP_SPEED_THRESHOLD
            )

            previously_moving = (
                previous_speed is not None
                and previous_speed
                >= self.MIN_MOVING_SPEED
            )

            if (
                currently_stopped
                and previously_moving
            ):

                self.stop_counts[
                    vehicle_id
                ] = (
                    self.stop_counts.get(
                        vehicle_id,
                        0,
                    )
                    + 1
                )

            self.previous_speeds[
                vehicle_id
            ] = speed

    # ----------------------------------------------------------------
    # Queue
    # ----------------------------------------------------------------

    def record_queue(
        self,
        queue_count,
    ):
        """
        Record current network queue size.
        """

        self.queue_history.append(
            queue_count
        )

        if queue_count > self.maximum_queue:

            self.maximum_queue = (
                queue_count
            )

    # ----------------------------------------------------------------
    # Calculate results
    # ----------------------------------------------------------------

    def calculate_results(
        self,
        simulation_time,
    ):
        """
        Calculate final experiment metrics.

        Waiting time, travel time, and speed are calculated
        for vehicles that completed their trips within the
        simulation horizon.
        """

        completed_vehicles = len(
            self.arrival_times
        )

        # -----------------------------------------------------------
        # Completion rate
        # -----------------------------------------------------------

        if self.scheduled_vehicles > 0:

            completion_rate = (
                completed_vehicles
                / self.scheduled_vehicles
                * 100.0
            )

        else:

            completion_rate = 0.0

        # -----------------------------------------------------------
        # Waiting time
        # -----------------------------------------------------------

        completed_waiting_times = []

        for vehicle_id in self.arrival_times:

            completed_waiting_times.append(
                self.waiting_times.get(
                    vehicle_id,
                    0.0,
                )
            )

        if completed_waiting_times:

            average_waiting_time = (
                sum(completed_waiting_times)
                / len(completed_waiting_times)
            )

        else:

            average_waiting_time = 0.0

        # -----------------------------------------------------------
        # Travel time
        # -----------------------------------------------------------

        travel_times = []

        for vehicle_id, arrival_time in (
            self.arrival_times.items()
        ):

            if vehicle_id not in self.departure_times:
                continue

            travel_time = (
                arrival_time
                - self.departure_times[
                    vehicle_id
                ]
            )

            if travel_time >= 0:

                travel_times.append(
                    travel_time
                )

        if travel_times:

            average_travel_time = (
                sum(travel_times)
                / len(travel_times)
            )

        else:

            average_travel_time = 0.0

        # -----------------------------------------------------------
        # Average speed
        # -----------------------------------------------------------

        completed_speeds = []

        for vehicle_id in self.arrival_times:

            samples = self.speed_samples.get(
                vehicle_id,
                0,
            )

            if samples <= 0:
                continue

            average_vehicle_speed = (
                self.speed_sums[
                    vehicle_id
                ]
                / samples
            )

            completed_speeds.append(
                average_vehicle_speed
            )

        if completed_speeds:

            average_speed = (
                sum(completed_speeds)
                / len(completed_speeds)
            )

        else:

            average_speed = 0.0

        # -----------------------------------------------------------
        # Total stops
        # -----------------------------------------------------------

        total_stops = 0

        for vehicle_id in self.arrival_times:

            total_stops += (
                self.stop_counts.get(
                    vehicle_id,
                    0,
                )
            )

        # -----------------------------------------------------------
        # Average stops per completed vehicle
        # -----------------------------------------------------------

        if completed_vehicles > 0:

            average_stops = (
                total_stops
                / completed_vehicles
            )

        else:

            average_stops = 0.0

        # -----------------------------------------------------------
        # Throughput
        # -----------------------------------------------------------

        if simulation_time > 0:

            throughput = (
                completed_vehicles
                / simulation_time
                * 3600.0
            )

        else:

            throughput = 0.0

        # -----------------------------------------------------------
        # Return results
        # -----------------------------------------------------------

        return {
            "scheduled_vehicles": (
                self.scheduled_vehicles
            ),

            "completed_vehicles": (
                completed_vehicles
            ),

            "completion_rate_percent": (
                round(
                    completion_rate,
                    3,
                )
            ),

            "average_waiting_time_s": (
                round(
                    average_waiting_time,
                    3,
                )
            ),

            "average_travel_time_s": (
                round(
                    average_travel_time,
                    3,
                )
            ),

            "maximum_queue_vehicles": (
                self.maximum_queue
            ),

            "average_speed_mps": (
                round(
                    average_speed,
                    3,
                )
            ),

            "throughput_vph": (
                round(
                    throughput,
                    3,
                )
            ),

            "total_stops": (
                total_stops
            ),

            "average_stops_per_completed_vehicle": (
                round(
                    average_stops,
                    3,
                )
            ),
        }