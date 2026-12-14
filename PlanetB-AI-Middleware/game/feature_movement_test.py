
from game.feature_tracker import FeatureTracker

if __name__ == "__main__":

    tracker = FeatureTracker()

    tests = [
        "Keep the camera unchanged",
        "Move the camera very slightly",
        "Move the camera a little further",
        "Move the camera a large distance",
        "Zoom in by one step",
        "Zoom out by one step"
    ]

    results = []

    for index, instruction in enumerate(tests, 1):

        print(f"\nTest {index}/{len(tests)}")

        tracker.set_reference()

        input(f"{instruction} and press Enter...")

        result = tracker.check_camera()

        print(result)

        results.append({
            "test": instruction,
            "result": result
        })

    print("\n========== TEST RESULTS ==========")

    for entry in results:

        print(f"\n{entry['test']}:")

        print(entry["result"])