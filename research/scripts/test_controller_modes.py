import requests
import json
import time

BASE_URL = "http://localhost:8000"
INTERSECTION_ID = "main_intersection"

PLAN_URL = (
    f"{BASE_URL}/api/v1/intersections/"
    f"{INTERSECTION_ID}/plan"
)

PERFORMANCE_URL = (
    f"{BASE_URL}/api/v1/intersections/"
    f"{INTERSECTION_ID}/performance"
)


def print_result(title, response):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)
    print("Status code:", response.status_code)

    try:
        print(json.dumps(response.json(), indent=4))
    except Exception:
        print(response.text)


# ---------------------------------------------------------
# 1. Switch to FIXED-TIME mode
# ---------------------------------------------------------

print("\nSwitching controller to FIXED-TIME mode...")

fixed_payload = {
    "adaptive_mode": False,
    "default_green_signal_duration": 30
}

response = requests.patch(
    PLAN_URL,
    json=fixed_payload,
    timeout=5
)

print_result("FIXED-TIME MODE RESPONSE", response)


# ---------------------------------------------------------
# 2. Read performance information
# ---------------------------------------------------------

response = requests.get(
    PERFORMANCE_URL,
    timeout=5
)

print_result("PERFORMANCE AFTER FIXED-TIME SETUP", response)


# ---------------------------------------------------------
# 3. Switch to ADAPTIVE mode
# ---------------------------------------------------------

print("\nSwitching controller to ADAPTIVE mode...")

adaptive_payload = {
    "adaptive_mode": True,
    "minimum_green_duration": 10,
    "maximum_green_duration": 120,
    "seconds_per_queued_vehicle": 2.0
}

response = requests.patch(
    PLAN_URL,
    json=adaptive_payload,
    timeout=5
)

print_result("ADAPTIVE MODE RESPONSE", response)


# ---------------------------------------------------------
# 4. Read performance information again
# ---------------------------------------------------------

response = requests.get(
    PERFORMANCE_URL,
    timeout=5
)

print_result("PERFORMANCE AFTER ADAPTIVE SETUP", response)


print()
print("=" * 70)
print("CONTROLLER MODE TEST COMPLETE")
print("=" * 70)