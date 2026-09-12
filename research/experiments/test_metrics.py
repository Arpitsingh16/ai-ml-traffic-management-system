"""
FlowSync AI - Metrics Module Test
"""

from metrics import MetricsCollector


def main():
    print("=== FlowSync AI: Metrics Module Test ===")

    metrics = MetricsCollector()

    # Simulate two vehicles entering at different times.
    metrics.record_departures(
        ["veh0", "veh1"],
        0.0,
    )

    metrics.record_departures(
        ["veh2"],
        10.0,
    )

    # Simulate vehicle states.
    metrics.record_vehicle_state(
        ["veh0", "veh1"],
        [10.0, 8.0],
        [0.0, 1.0],
    )

    metrics.record_vehicle_state(
        ["veh0", "veh1", "veh2"],
        [11.0, 9.0, 7.0],
        [0.0, 1.0, 2.0],
    )

    # Simulate queue measurements.
    metrics.record_queue(2)
    metrics.record_queue(4)
    metrics.record_queue(1)

    # Simulate completed vehicles.
    metrics.record_arrivals(
        ["veh0"],
        40.0,
    )

    metrics.record_arrivals(
        ["veh1"],
        50.0,
    )

    results = metrics.calculate_results(60.0)

    print()
    print("=== TEST RESULTS ===")

    for key, value in results.items():
        print(f"{key}: {value}")

    print()
    print("=== EXPECTED CHECKS ===")

    assert results["completed_vehicles"] == 2
    assert results["maximum_queue_vehicles"] == 4

    assert results["average_travel_time_s"] == 45.0

    assert results["throughput_vph"] == 120.0

    print("Completed vehicle count: PASS")
    print("Maximum queue: PASS")
    print("Average travel time: PASS")
    print("Throughput: PASS")

    print()
    print("=== METRICS MODULE TEST PASSED ===")


if __name__ == "__main__":
    main()