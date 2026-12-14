
import cv2
import numpy as np

from game.game_controller import GameController


class ViewDetector:

    def __init__(self):
        self.controller = GameController()

    def detect_view(self):

        screenshot = self.controller.capture_screen()

        image = np.array(screenshot)

        height, width = image.shape[:2]

        # Research points UI region
        region = image[
            int(height * 0.045):int(height * 0.15),
            int(width * 0.52):int(width * 0.76)
        ]

        hsv = cv2.cvtColor(
            region,
            cv2.COLOR_RGB2HSV
        )

        # Detect purple UI elements
        lower = np.array([110, 30, 150])
        upper = np.array([145, 150, 255])

        mask = cv2.inRange(hsv, lower, upper)

        purple_ratio = (
            np.count_nonzero(mask) / mask.size
        )

        if purple_ratio >= 0.07:
            mode = "DETAIL_VIEW"

        elif purple_ratio <= 0.01:
            mode = "OVERVIEW"

        else:
            mode = "UNKNOWN"

        return {
            "view": mode,
            "purple_ratio": round(float(purple_ratio), 4)
        }


if __name__ == "__main__":

    detector = ViewDetector()

    result = detector.detect_view()

    print(result)
