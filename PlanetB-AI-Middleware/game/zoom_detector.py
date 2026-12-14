
import cv2
import numpy as np

from game.zoom_controller import ZoomController


class ZoomDetector:

    def __init__(self):

        self.zoom = ZoomController()

    def capture_map(self):

        screenshot = self.zoom.controller.capture_screen()

        image = np.array(screenshot)

        height, width = image.shape[:2]

        region = image[
            int(height * 0.23):int(height * 0.80),
            int(width * 0.20):int(width * 0.80)
        ]

        return region

    def compare_images(self, before, after):

        if before.shape != after.shape:

            raise ValueError("Image dimensions changed!")

        difference = cv2.absdiff(before, after)

        return float(np.mean(difference))

    def detect_max_zoom(self):

        self.zoom.center_mouse()

        before = self.capture_map()

        self.zoom.zoom_in(1)

        after = self.capture_map()

        difference = self.compare_images(
            before,
            after
        )

        print(f"Image difference: {difference:.4f}")

        max_zoom = difference < 1.0

        return {
            "max_zoom": max_zoom,
            "difference": round(difference, 4)
        }


if __name__ == "__main__":

    detector = ZoomDetector()

    result = detector.detect_max_zoom()

    print(result)
