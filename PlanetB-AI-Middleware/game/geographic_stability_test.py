
import time

from game.geographic_camera_tracker import (
    GeographicCameraTracker
)


if __name__ == "__main__":

    tracker = GeographicCameraTracker()

    print("Creating geographic reference...")

    tracker.set_reference()

    if len(tracker.reference) != len(tracker.points):

        print("Incomplete reference!")
        raise SystemExit(1)

    results = {
        "STABLE": 0,
        "CHANGED": 0,
        "UNKNOWN": 0
    }

    print("\nStarting geographic stability test...")
    print("Do not move the camera!")

    start_time = time.perf_counter()

    for attempt in range(1, 11):

        time.sleep(2)

        print(f"\nTest {attempt}/10")

        measurement_start = time.perf_counter()

        result = tracker.check_camera()

        duration = (
            time.perf_counter() - measurement_start
        )

        results[result["status"]] += 1

        print(result)

        print(
            f"Measurement duration: "
            f"{duration:.2f} seconds"
        )

    total_duration = (
        time.perf_counter() - start_time
    )

    print("\n========== TEST RESULTS ==========")

    print("Stable:", results["STABLE"])
    print("Changed:", results["CHANGED"])
    print("Unknown:", results["UNKNOWN"])

    print(
        f"Total duration: "
        f"{total_duration:.2f} seconds"
    )
