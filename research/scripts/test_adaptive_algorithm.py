# test_adaptive_algorithm.py
# Offline verification of the adaptive green-time formula

MIN_GREEN = 10
MAX_GREEN = 120
SECONDS_PER_PCU = 2.0


def calculate_green_time(pcu):
    """
    Reproduces the adaptive green-time formula used
    by the current traffic controller.
    """
    duration = MIN_GREEN + (pcu * SECONDS_PER_PCU)

    # Clamp between minimum and maximum green time
    duration = max(MIN_GREEN, min(MAX_GREEN, duration))

    return duration


test_cases = [
    {
        "name": "Very Low Traffic",
        "north": 1,
        "south": 1,
        "east": 1,
        "west": 1,
    },
    {
        "name": "North-South Heavy",
        "north": 20,
        "south": 20,
        "east": 2,
        "west": 2,
    },
    {
        "name": "East-West Heavy",
        "north": 2,
        "south": 2,
        "east": 20,
        "west": 20,
    },
    {
        "name": "Balanced Traffic",
        "north": 15,
        "south": 15,
        "east": 15,
        "west": 15,
    },
    {
        "name": "Extremely Heavy Traffic",
        "north": 60,
        "south": 60,
        "east": 60,
        "west": 60,
    },
]


print("=" * 65)
print("ADAPTIVE TRAFFIC SIGNAL ALGORITHM VERIFICATION")
print("=" * 65)

for case in test_cases:

    ns_pcu = case["north"] + case["south"]
    ew_pcu = case["east"] + case["west"]

    ns_green = calculate_green_time(ns_pcu)
    ew_green = calculate_green_time(ew_pcu)

    total_vehicles = (
        case["north"]
        + case["south"]
        + case["east"]
        + case["west"]
    )

    print()
    print(f"Scenario: {case['name']}")
    print("-" * 65)

    print(
        f"Traffic counts: "
        f"N={case['north']}, "
        f"S={case['south']}, "
        f"E={case['east']}, "
        f"W={case['west']}"
    )

    print(f"Total vehicles : {total_vehicles}")
    print(f"NS demand      : {ns_pcu} PCU")
    print(f"EW demand      : {ew_pcu} PCU")

    print(f"NS green time  : {ns_green:.1f} seconds")
    print(f"EW green time  : {ew_green:.1f} seconds")


print()
print("=" * 65)
print("VERIFICATION COMPLETE")
print("=" * 65)