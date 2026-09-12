import json
import urllib.request
import urllib.error


API_URL = "http://localhost:8000"


def main():
    print("=" * 60)
    print("AI TRAFFIC MANAGEMENT - API CHECK")
    print("=" * 60)

    # ---------------------------------------------------------
    # 1. Check whether the backend is reachable
    # ---------------------------------------------------------
    print("\n[1] Checking backend...")

    try:
        with urllib.request.urlopen(
            f"{API_URL}/health",
            timeout=5
        ) as response:
            health = response.read().decode("utf-8")

        print("Backend is reachable.")
        print("Health response:")
        print(health)

    except Exception as error:
        print("\nERROR: Could not connect to the backend.")
        print(error)
        print("\nMake sure the backend is running:")
        print("python -m uvicorn app.main:app --reload")
        return

    # ---------------------------------------------------------
    # 2. Download OpenAPI specification
    # ---------------------------------------------------------
    print("\n[2] Reading backend API specification...")

    try:
        with urllib.request.urlopen(
            f"{API_URL}/openapi.json",
            timeout=5
        ) as response:
            specification = json.loads(
                response.read().decode("utf-8")
            )

    except Exception as error:
        print("\nERROR: Could not read /openapi.json")
        print(error)
        return

    print("API specification loaded.")

    # ---------------------------------------------------------
    # 3. Find traffic-count related endpoints
    # ---------------------------------------------------------
    print("\n[3] Searching for traffic/count endpoints...")
    print("-" * 60)

    paths = specification.get("paths", {})

    found = False

    for path, methods in paths.items():

        if "count" not in path.lower() and "intersection" not in path.lower():
            continue

        found = True

        print(f"\nPATH: {path}")

        for method, details in methods.items():

            if method.lower() not in {
                "get",
                "post",
                "put",
                "patch",
                "delete"
            }:
                continue

            print(f"METHOD: {method.upper()}")

            summary = details.get("summary")
            description = details.get("description")

            if summary:
                print(f"SUMMARY: {summary}")

            if description:
                print(f"DESCRIPTION: {description}")

            # -------------------------------------------------
            # Parameters
            # -------------------------------------------------
            parameters = details.get("parameters", [])

            if parameters:
                print("PARAMETERS:")

                for parameter in parameters:
                    name = parameter.get("name")
                    location = parameter.get("in")
                    required = parameter.get("required", False)

                    print(
                        f"  - {name} "
                        f"(location={location}, required={required})"
                    )

            # -------------------------------------------------
            # Request body
            # -------------------------------------------------
            request_body = details.get("requestBody")

            if request_body:
                print("REQUEST BODY:")

                content = request_body.get("content", {})

                for content_type, content_details in content.items():

                    print(f"  Content-Type: {content_type}")

                    schema = content_details.get("schema", {})

                    print(
                        "  Schema:",
                        json.dumps(
                            schema,
                            indent=4
                        )
                    )

    if not found:
        print("No obvious count/intersection endpoint was found.")

    # ---------------------------------------------------------
    # 4. Print all API paths
    # ---------------------------------------------------------
    print("\n")
    print("=" * 60)
    print("ALL AVAILABLE API ENDPOINTS")
    print("=" * 60)

    for path, methods in paths.items():

        method_names = [
            method.upper()
            for method in methods.keys()
            if method.lower() in {
                "get",
                "post",
                "put",
                "patch",
                "delete"
            }
        ]

        if method_names:
            print(
                f"{', '.join(method_names):8} {path}"
            )

    print("\n" + "=" * 60)
    print("API CHECK COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()