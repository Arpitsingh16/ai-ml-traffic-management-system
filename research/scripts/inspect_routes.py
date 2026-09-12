import requests
import json

BASE_URL = "http://localhost:8000"

print("=" * 70)
print("API ROUTE INSPECTION")
print("=" * 70)

# Try the standard FastAPI OpenAPI locations
paths = [
    "/openapi.json",
    "/api/openapi.json",
    "/api/v1/openapi.json",
]

for path in paths:
    print(f"\nChecking: {BASE_URL}{path}")

    try:
        response = requests.get(
            BASE_URL + path,
            timeout=5
        )

        print("Status:", response.status_code)

        if response.status_code == 200:
            data = response.json()

            print("\nAvailable endpoints:\n")

            for route, methods in data.get("paths", {}).items():
                method_names = ", ".join(
                    method.upper()
                    for method in methods.keys()
                )

                print(f"{method_names:12} {route}")

            print("\nOpenAPI specification found.")
            break

        else:
            print("Not available.")

    except requests.exceptions.RequestException as error:
        print("Request failed:", error)


print("\n" + "=" * 70)
print("ROUTE INSPECTION COMPLETE")
print("=" * 70)