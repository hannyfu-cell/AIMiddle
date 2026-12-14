
import time

from game.camera_tracker import CameraTracker


if __name__ == "__main__":

    tracker = CameraTracker()

    tracker.set_reference()

    scores = []

    print("\nStarting camera stability test...")
    print("Do not move the camera!")

    for attempt in range(1, 11):

        time.sleep(2)

        result = tracker.check_camera()

        difference = result["difference"]

        if difference is None:

            print("Image dimensions changed!")
            break

        scores.append(difference)

        print(
            f"Test {attempt}/10: "
            f"Difference = {difference:.4f} | "
            f"Changed = {result['changed']}"
        )

    if scores:

        print("\nTest results:")

        print(f"Minimum: {min(scores):.4f}")
        print(f"Maximum: {max(scores):.4f}")
        print(f"Average: {sum(scores) / len(scores):.4f}")
