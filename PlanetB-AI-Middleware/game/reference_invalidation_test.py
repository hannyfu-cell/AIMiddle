
from game.geographic_camera_tracker import GeographicCameraTracker

if __name__ == "__main__":

    tracker = GeographicCameraTracker()

    print("\n========== REFERENCE INVALIDATION TEST ==========")

    print("\n1. Creating reference...")

    if not tracker.set_reference():

        print("Reference creation failed!")

        raise SystemExit(1)

    print("\n2. Checking valid reference...")

    result = tracker.check_camera()

    print(result)

    if result["status"] != "STABLE":

        print("Test failed: Reference is not stable!")

        raise SystemExit(1)

    print("Test: PASS")

    print("\n3. Invalidating reference...")

    tracker.invalidate_reference()

    print("Reference:", tracker.reference)

    print(
        "Reference window size:",
        tracker.reference_window_size
    )

    print("\n4. Checking invalidated reference...")

    result = tracker.check_camera()

    print(result)

    if (
        result["status"] != "UNKNOWN"
        or tracker.reference is not None
        or tracker.reference_window_size is not None
    ):

        print("Test: FAIL")

        raise SystemExit(1)

    print("Test: PASS")

    print("\n5. Rebuilding reference...")

    if not tracker.set_reference():

        print("Reference rebuilding failed!")

        raise SystemExit(1)

    print("\n6. Checking rebuilt reference...")

    result = tracker.check_camera()

    print(result)

    if result["status"] != "STABLE":

        print("Test: FAIL")

        raise SystemExit(1)

    print("Test: PASS")

    print("\nAll invalidation tests passed!")