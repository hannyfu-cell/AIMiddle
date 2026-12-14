
import time

from game.geographic_camera_tracker import GeographicCameraTracker
from game.zoom_controller import ZoomController


if __name__ == "__main__":

    tracker = GeographicCameraTracker()

    zoom = ZoomController()

    tests = [
        ("Unchanged camera", 0),
        ("Zoom in one step", 1),
        ("Zoom out one step", -1),
        ("Zoom out two steps", -2),
        ("Zoom in two steps", 2)
    ]

    print("\n========== GEOGRAPHIC ZOOM TEST ==========")

    for name, steps in tests:

        print(f"\n========== {name} ==========")

        print("Creating reference...")

        tracker.set_reference()

        if len(tracker.reference) != len(tracker.points):

            print("Incomplete reference!")
            print("Test aborted.")

            break

        # Center mouse before zooming
        zoom.center_mouse()

        if steps > 0:

            zoom.zoom_in(steps)

        elif steps < 0:

            zoom.zoom_out(abs(steps))

        time.sleep(1.0)

        # Verify that detail view is still visible
        view = zoom.view_detector.detect_view()

        if view["view"] != "DETAIL_VIEW":

            print("Detail view unavailable!")
            print("Test aborted.")

            break

        start = time.perf_counter()

        result = tracker.check_camera()

        duration = time.perf_counter() - start

        print("\nResult:", result)

        expected = "STABLE" if steps == 0 else "CHANGED"

        print("Expected:", expected)

        if result["status"] == expected:

            print("Test: PASS")

        else:

            print("Test: FAIL")

        print(f"Duration: {duration:.2f} seconds")

    print("\nGeographic zoom test completed!")
