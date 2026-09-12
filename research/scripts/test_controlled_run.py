import requests
import time
import json

BASE_URL = "http://localhost:8000"
INTERSECTION_ID = "main_intersection"

START_URL = (
    f"{BASE_URL}/api/v1/intersections/"
    f"{INTERSECTION_ID}/start"
)

STOP_URL = (
    f"{BASE_URL}/api/v1/intersections/"
    f"{INTERSECTION_ID}/stop"
)

COUNTS_URL = (
    f"{BASE_URL}/api/v1/intersections/"
    f"{INTERSECTION_ID}/counts"
)

PERFORMANCE_URL = (
    f"{BASE_URL}/api/v1/intersections/"
    f"{INTERSECTION_ID}/performance"
)


def get_performance(label):
    response = requests.get(
        PERFORMANCE_URL,
        timeout=5
    )

    print()
    print("-" * 70)
    print(label)
    print("-" * 70)
    print(json.dumps(response.json(), indent=4))

    return response.json()


def send_counts(north, south, east, west):

    payload = {
        "counts": {
            "north": north,
            "south": south,
            "east": east,
            "west": west
        },
        "intersection_id": INTERSECTION_ID
    }

    response = requests.post(
        COUNTS_URL,
        json=payload,
        timeout=5
    )

    print()
    print("Traffic counts sent:")
    print(
        f"N={north}, S={south}, "
        f"E={east}, W={west}"
    )

    print("Status:", response.status_code)

    if response.status_code != 200:
        print(response.text)

    return response


print("=" * 70)
print("CONTROLLED ADAPTIVE CONTROLLER RUN")
print("=" * 70)


# ---------------------------------------------------------
# 1. Make sure adaptive mode is enabled
# ---------------------------------------------------------

print("\nSetting ADAPTIVE mode...")

adaptive_payload = {
    "adaptive_mode": True,
    "minimum_green_duration": 10,
    "maximum_green_duration": 120,
    "seconds_per_queued_vehicle": 2.0
}

response = requests.patch(
    f"{BASE_URL}/api/v1/intersections/{INTERSECTION_ID}/plan",
    json=adaptive_payload,
    timeout=5
)

print("Status:", response.status_code)

if response.status_code != 200:
    print(response.text)
    raise SystemExit


# ---------------------------------------------------------
# 2. Record initial performance
# ---------------------------------------------------------

get_performance("INITIAL PERFORMANCE")


# ---------------------------------------------------------
# 3. Send controlled traffic demand
# ---------------------------------------------------------

send_counts(
    north=20,
    south=20,
    east=2,
    west=2
)


# ---------------------------------------------------------
# 4. Start controller
# ---------------------------------------------------------

print("\nStarting controller...")

response = requests.post(
    START_URL,
    timeout=5
)

print("Status:", response.status_code)

if response.status_code != 200:
    print(response.text)
    raise SystemExit


# ---------------------------------------------------------
# 5. Let controller operate
# ---------------------------------------------------------

print("\nController running for 20 seconds...")

for second in range(1, 21):

    time.sleep(1)

    if second % 5 == 0:
        get_performance(
            f"PERFORMANCE AFTER {second} SECONDS"
        )


# ---------------------------------------------------------
# 6. Stop controller
# ---------------------------------------------------------

print("\nStopping controller...")

response = requests.post(
    STOP_URL,
    timeout=5
)

print("Status:", response.status_code)

if response.status_code != 200:
    print(response.text)


# ---------------------------------------------------------
# 7. Final performance
# ---------------------------------------------------------

get_performance("FINAL PERFORMANCE")


print()
print("=" * 70)
print("CONTROLLED RUN COMPLETE")
print("=" * 70)