import csv
import os
import shutil
import traci


SUMO_CONFIG = "research/sumo/flowsync.sumocfg"
OUTPUT_FILE = "research/results/baseline_metrics.csv"


def main():
    print("=== FlowSync AI: Research Metrics Collector ===")

    sumo_binary = shutil.which("sumo")

    if sumo_binary is None:
        raise RuntimeError("SUMO was not found in PATH.")

    os.makedirs("research/results", exist_ok=True)

    traci.start([
        sumo_binary,
        "--no-step-log",
        "-c",
        SUMO_CONFIG,
    ])

    print("SUMO started.")

    total_steps = 0
    total_arrived = 0

    # Vehicle-level measurements
    vehicle_waiting = {}
    vehicle_departure = {}
    vehicle_arrival = {}
    vehicle_speed_sum = {}
    vehicle_speed_samples = {}

    max_queue = 0

    while traci.simulation.getMinExpectedNumber() > 0:

        traci.simulationStep()
        total_steps += 1

        # ---------------------------------------------
        # Vehicles currently inside SUMO
        # ---------------------------------------------

        vehicle_ids = traci.vehicle.getIDList()

        for vehicle_id in vehicle_ids:

            # Record departure time once
            if vehicle_id not in vehicle_departure:
                vehicle_departure[vehicle_id] = (
                    traci.simulation.getTime()
                )

            # Current accumulated waiting time
            waiting_time = traci.vehicle.getAccumulatedWaitingTime(
                vehicle_id
            )

            vehicle_waiting[vehicle_id] = waiting_time

            # Speed
            speed = traci.vehicle.getSpeed(vehicle_id)

            vehicle_speed_sum[vehicle_id] = (
                vehicle_speed_sum.get(vehicle_id, 0.0) + speed
            )

            vehicle_speed_samples[vehicle_id] = (
                vehicle_speed_samples.get(vehicle_id, 0) + 1
            )

        # ---------------------------------------------
        # Queue measurement
        #
        # A vehicle travelling below 0.1 m/s is considered
        # queued for this research baseline.
        # ---------------------------------------------

        current_queue = 0

        for vehicle_id in vehicle_ids:

            speed = traci.vehicle.getSpeed(vehicle_id)

            if speed < 0.1:
                current_queue += 1

        max_queue = max(max_queue, current_queue)

        # ---------------------------------------------
        # Vehicles that completed their trips
        # ---------------------------------------------

        arrived_ids = traci.simulation.getArrivedIDList()

        for vehicle_id in arrived_ids:

            total_arrived += 1

            vehicle_arrival[vehicle_id] = (
                traci.simulation.getTime()
            )

    # ---------------------------------------------
    # Calculate vehicle-level metrics
    # ---------------------------------------------

    completed_waiting_times = []
    travel_times = []
    average_speeds = []

    for vehicle_id in vehicle_arrival:

        if vehicle_id in vehicle_waiting:
            completed_waiting_times.append(
                vehicle_waiting[vehicle_id]
            )

        if vehicle_id in vehicle_departure:

            travel_time = (
                vehicle_arrival[vehicle_id]
                - vehicle_departure[vehicle_id]
            )

            travel_times.append(travel_time)

        if vehicle_id in vehicle_speed_samples:

            avg_speed = (
                vehicle_speed_sum[vehicle_id]
                / vehicle_speed_samples[vehicle_id]
            )

            average_speeds.append(avg_speed)

    # ---------------------------------------------
    # Final averages
    # ---------------------------------------------

    if completed_waiting_times:
        average_waiting_time = (
            sum(completed_waiting_times)
            / len(completed_waiting_times)
        )
    else:
        average_waiting_time = 0.0

    if travel_times:
        average_travel_time = (
            sum(travel_times)
            / len(travel_times)
        )
    else:
        average_travel_time = 0.0

    if average_speeds:
        average_speed = (
            sum(average_speeds)
            / len(average_speeds)
        )
    else:
        average_speed = 0.0

    # ---------------------------------------------
    # Throughput
    #
    # Completed vehicles per hour.
    # ---------------------------------------------

    simulation_time_seconds = traci.simulation.getTime()

    if simulation_time_seconds > 0:
        throughput_vph = (
            total_arrived
            / simulation_time_seconds
            * 3600
        )
    else:
        throughput_vph = 0.0

    # ---------------------------------------------
    # Display results
    # ---------------------------------------------

    print()
    print("=== RESULTS ===")
    print(f"Simulation time: {simulation_time_seconds:.1f} s")
    print(f"Simulation steps: {total_steps}")
    print(f"Completed vehicles: {total_arrived}")
    print(
        f"Average waiting time: "
        f"{average_waiting_time:.3f} s"
    )
    print(
        f"Average travel time: "
        f"{average_travel_time:.3f} s"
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
        f"{throughput_vph:.3f} vehicles/hour"
    )

    # ---------------------------------------------
    # Save CSV
    # ---------------------------------------------

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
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
            round(simulation_time_seconds, 3),
            total_steps,
            total_arrived,
            round(average_waiting_time, 3),
            round(average_travel_time, 3),
            max_queue,
            round(average_speed, 3),
            round(throughput_vph, 3),
        ])

    traci.close()

    print()
    print(f"Results saved to: {OUTPUT_FILE}")
    print("SUMO closed.")
    print("=== METRICS COLLECTION COMPLETE ===")


if __name__ == "__main__":
    main()