import requests
import json

BASE_URL = "http://localhost:8000"
INTERSECTION_ID = "main_intersection"

print("=" * 70)
print("TRAFFIC MANAGEMENT PERFORMANCE INSPECTION")
print("=" * 70)

# ---------------------------------------------------------
# 1. Check backend health
# ---------------------------------------------------------

print("\n[1] Checking backend health...")

try:
    response = requests.get(
        f"{BASE_URL}/health",
        timeout=5
    )

    print("Status code:", response.status_code)
    print("Response:", response.text)

except requests.exceptions.RequestException as error:
    print("ERROR: Could not connect to backend.")
    print(error)
    raise SystemExit


# ---------------------------------------------------------
# 2. Get current performance metrics
# ---------------------------------------------------------

print("\n[2] Getting performance metrics...")

try:
    response = requests.get(
        f"{BASE_URL}/api/v1/intersections/"
        f"{INTERSECTION_ID}/performance",
        timeout=5
    )

    print("Status code:", response.status_code)

    if response.status_code == 200:
        data = response.json()

        print("\nPerformance data:")
        print(json.dumps(data, indent=4))

    else:
        print("ERROR:")
        print(response.text)

except requests.exceptions.RequestException as error:
    print("ERROR: Could not retrieve performance metrics.")
    print(error)


# ---------------------------------------------------------
# 3. Get OpenAPI documentation
# ---------------------------------------------------------

print("\n[3] Checking available API endpoints...")

try:
    response = requests.get(
        f"{BASE_URL}/api/docs",
        timeout=5
    )

    print("API docs status code:", response.status_code)

except requests.exceptions.RequestException as error:
    print("Could not check API documentation.")
    print(error)


print("\n" + "=" * 70)
print("INSPECTION COMPLETE")
print("=" * 70)