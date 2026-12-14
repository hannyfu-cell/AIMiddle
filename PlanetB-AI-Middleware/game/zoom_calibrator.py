
from game.zoom_detector import ZoomDetector


class ZoomCalibrator:

    def __init__(self):

        self.detector = ZoomDetector()

        self.zoom = self.detector.zoom

    def calibrate(self, max_attempts=15):

        print("Starting zoom calibration...")

        if not self.zoom.ensure_detail_view():

            print("Detail view could not be reached!")

            return False

        confirmations = 0

        for attempt in range(1, max_attempts + 1):

            print(
                f"\nCalibration attempt "
                f"{attempt}/{max_attempts}"
            )

            result = self.detector.detect_max_zoom()

            if result["max_zoom"]:

                confirmations += 1

                print(
                    f"Max zoom confirmation: "
                    f"{confirmations}/2"
                )

                if confirmations >= 2:

                    print("Maximum zoom reached!")

                    return True

            else:

                confirmations = 0

        print("Zoom calibration failed!")

        return False

    def set_scan_zoom(self, steps_from_max=2):

        if not self.calibrate():

            return False

        print("Setting scan zoom...")

        for step in range(steps_from_max):

            self.zoom.zoom_out(1)

            print(
                f"Zoom out: "
                f"{step + 1}/{steps_from_max}"
            )

        view = self.zoom.view_detector.detect_view()

        if view["view"] != "DETAIL_VIEW":

            print("Invalid scan view!")

            return False

        print("Scan zoom configured!")

        return True


if __name__ == "__main__":

    calibrator = ZoomCalibrator()

    success = calibrator.set_scan_zoom()

    print("\nSuccess:", success)

    if success:

        screenshot = calibrator.zoom.controller.capture_screen()

        screenshot.save("scan_zoom.png")

        print("Saved: scan_zoom.png")
