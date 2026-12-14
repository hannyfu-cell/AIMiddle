
import cv2
import numpy as np

from game.game_controller import GameController


class CameraTracker:

    def __init__(self):

        self.controller = GameController()

        self.reference = None

        self.threshold = 1.0

    def capture_map(self):

        screenshot = self.controller.capture_screen()

        image = np.array(screenshot)

        height, width = image.shape[:2]

        region = image[
            int(height * 0.23):int(height * 0.80),
            int(width * 0.20):int(width * 0.80)
        ]

        return region

    def set_reference(self):

        self.reference = self.capture_map()

        print("Camera reference saved!")

    def check_camera(self):

        if self.reference is None:

            raise RuntimeError(
                "No camera reference available!"
            )

        current = self.capture_map()

        if current.shape != self.reference.shape:

            return {
                "changed": True,
                "difference": None
            }

        difference = cv2.absdiff(
            self.reference,
            current
        )

        score = float(np.mean(difference))

        return {
            "changed": score >= self.threshold,
            "difference": round(score, 4)
        }


if __name__ == "__main__":

    tracker = CameraTracker()

    tracker.set_reference()

    input(
        "\nKeep the camera unchanged "
        "and press Enter..."
    )

    print(tracker.check_camera())

    input(
        "\nMove the camera "
        "and press Enter..."
    )

    print(tracker.check_camera())
