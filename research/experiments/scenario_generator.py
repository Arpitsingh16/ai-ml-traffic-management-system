"""
FlowSync AI - SUMO Traffic Scenario Generator

Creates reproducible SUMO route files for research scenarios.

The original flowsync.rou.xml is not modified.
"""

import os
import random
import xml.etree.ElementTree as ET


# ------------------------------------------------------------
# Project paths
# ------------------------------------------------------------

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
    )
)

OUTPUT_DIR = os.path.join(
    PROJECT_ROOT,
    "research",
    "experiments",
    "generated_routes",
)


# ------------------------------------------------------------
# Actual SUMO routes
# ------------------------------------------------------------

ROUTES = {
    "north": {
        "route_id": "route_north",
        "edges": "north_to_center center_to_south",
    },
    "south": {
        "route_id": "route_south",
        "edges": "south_to_center center_to_north",
    },
    "east": {
        "route_id": "route_east",
        "edges": "east_to_center center_to_west",
    },
    "west": {
        "route_id": "route_west",
        "edges": "west_to_center center_to_east",
    },
}


# ------------------------------------------------------------
# Scenario generation
# ------------------------------------------------------------

def generate_route_file(
    scenario_name,
    traffic_rates,
    seed,
    begin=0,
    end=600,
):
    """
    Generate a SUMO route file.

    Parameters
    ----------
    scenario_name : str
        Name of the traffic scenario.

    traffic_rates : dict
        Vehicles/hour for each approach.

    seed : int
        Random seed for reproducibility.

    begin : int
        Traffic generation start time.

    end : int
        Traffic generation end time.

    Returns
    -------
    str
        Path to generated route file.
    """

    random.seed(seed)

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True,
    )

    filename = (
        f"{scenario_name}_seed_{seed}.rou.xml"
    )

    output_path = os.path.join(
        OUTPUT_DIR,
        filename,
    )

    root = ET.Element("routes")

    # --------------------------------------------------------
    # Vehicle type
    # --------------------------------------------------------

    ET.SubElement(
        root,
        "vType",
        {
            "id": "passenger",
            "accel": "2.6",
            "decel": "4.5",
            "sigma": "0.5",
            "length": "5.0",
            "minGap": "2.5",
            "maxSpeed": "13.89",
        },
    )

    # --------------------------------------------------------
    # Routes
    # --------------------------------------------------------

    for direction in ROUTES:

        route = ROUTES[direction]

        ET.SubElement(
            root,
            "route",
            {
                "id": route["route_id"],
                "edges": route["edges"],
            },
        )

    # --------------------------------------------------------
    # Generate all vehicles in memory first
    # --------------------------------------------------------

    vehicles = []

    vehicle_counter = 0

    for direction, rate in traffic_rates.items():

        if rate <= 0:
            continue

        route_id = ROUTES[direction]["route_id"]

        # Vehicles/hour -> seconds/vehicle
        interval = 3600.0 / rate

        current_time = float(begin)

        while current_time < end:

            # Reproducible small departure-time variation.
            jitter = random.uniform(
                -0.25,
                0.25,
            )

            depart_time = max(
                float(begin),
                current_time + jitter,
            )

            if depart_time >= end:
                break

            vehicle_id = (
                f"{direction}_{vehicle_counter}"
            )

            vehicles.append(
                {
                    "id": vehicle_id,
                    "type": "passenger",
                    "route": route_id,
                    "depart": depart_time,
                    "departLane": "best",
                    "departSpeed": "max",
                }
            )

            vehicle_counter += 1
            current_time += interval

    # --------------------------------------------------------
    # CRITICAL:
    # SUMO requires vehicles to be ordered by departure time.
    # --------------------------------------------------------

    vehicles.sort(
        key=lambda vehicle: vehicle["depart"]
    )

    # --------------------------------------------------------
    # Add vehicles to XML in chronological order
    # --------------------------------------------------------

    for vehicle in vehicles:

        ET.SubElement(
            root,
            "vehicle",
            {
                "id": vehicle["id"],
                "type": vehicle["type"],
                "route": vehicle["route"],
                "depart": f"{vehicle['depart']:.2f}",
                "departLane": vehicle["departLane"],
                "departSpeed": vehicle["departSpeed"],
            },
        )

    # --------------------------------------------------------
    # Write XML
    # --------------------------------------------------------

    tree = ET.ElementTree(root)

    ET.indent(
        tree,
        space="    ",
    )

    tree.write(
        output_path,
        encoding="UTF-8",
        xml_declaration=True,
    )

    return output_path


# ------------------------------------------------------------
# Command-line test
# ------------------------------------------------------------

if __name__ == "__main__":

    test_rates = {
        "north": 300,
        "south": 300,
        "east": 300,
        "west": 300,
    }

    path = generate_route_file(
        scenario_name="test",
        traffic_rates=test_rates,
        seed=1,
    )

    print("Generated route file:")
    print(path)