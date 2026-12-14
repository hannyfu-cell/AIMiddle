
import time

from game.feature_tracker import FeatureTracker


if __name__ == "__main__":

    tracker = FeatureTracker()

    tracker.set_reference()

    movements = []
    match_counts = []

    print("\nStarting feature stability test...")
    print("Do not move the camera!")

    for attempt in range(1, 11):

        time.sleep(2)

        result = tracker.check_camera()

        print(f"\nTest {attempt}/10:")
        print(result)

        if result["status"] != "OK":

            print("Feature tracking unreliable!")

            continue

        movements.append(
            result["median_movement"]
        )

        match_counts.append(
            result["matches"]
        )

    print("\nTest results:")

    print(
        f"Successful measurements: "
        f"{len(movements)}/10"
    )

    if movements:

        print(
            f"Minimum movement: "
            f"{min(movements):.4f} px"
        )

        print(
            f"Maximum movement: "
            f"{max(movements):.4f} px"
        )

        print(
            f"Average movement: "
            f"{sum(movements) / len(movements):.4f} px"
        )

        print(
            f"Minimum matches: "
            f"{min(match_counts)}"
        )
