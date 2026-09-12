import json
import urllib.request
import urllib.error


API_URL = "http://localhost:8000"
INTERSECTION_ID = "main_intersection"


def submit_counts(north, south, east, west):
    """
    Send vehicle counts to the existing traffic controller.
    """

    url = f"{API_URL}/api/v1/intersections/{INTERSECTION_ID}/counts"

    data = {
        "counts": {
            "north": north,
            "south": south,
            "east": east,
            "west": west
        },
        "intersection_id": INTERSECTION_ID
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            response_data = response.read().decode("utf-8")

        return json.loads(response_data)

    except urllib.error.HTTPError as error:
        print(f"\nHTTP ERROR: {error.code}")

        error_body = error.read().decode("utf-8")
        print(error_body)

        return None

    except Exception as error:
        print("\nERROR:")
        print(error)

        return None


def print_result(result):
    if result is None:
        return

    print("\n" + "=" * 60)
    print("CONTROLLER RESPONSE")
    print("=" * 60)

    print(f"Intersection : {result.get('intersection_id')}")
    print(f"Phase        : {result.get('current_phase')}")
    print(f"Total vehicles: {result.get('total_vehicles')}")
    print(f"Average wait : {result.get('average_wait_time')}")
    print(f"Cycles       : {result.get('cycles_completed')}")
    print(f"Adaptive mode: {result.get('adaptive_mode')}")

    print("\nVehicle counts:")

    for direction, count in result.get("vehicle_counts", {}).items():
        print(f"  {direction}: {count}")

    print("\n" + "=" * 60)


def main():
    print("=" * 60)
    print("TRAFFIC CONTROLLER API TEST")
    print("=" * 60)

    print("\nSending test traffic:")
    print("North = 20")
    print("South = 20")
    print("East  = 2")
    print("West  = 2")

    result = submit_counts(
        north=20,
        south=20,
        east=2,
        west=2
    )

    print_result(result)


if __name__ == "__main__":
    main()