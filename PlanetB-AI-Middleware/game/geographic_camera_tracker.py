
from game.tile_info import TileInfo


class GeographicCameraTracker:

    def __init__(self):

        self.tile_info = TileInfo()

        self.reference = None

        self.reference_window_size = None

        self.points = []

        self.update_points()

    def get_window_size(self):

        game = self.tile_info.controller.game

        return game.width, game.height

    def update_points(self):

        width, height = self.get_window_size()

        self.points = [
            (int(width * 0.30), int(height * 0.30)),
            (int(width * 0.70), int(height * 0.30)),
            (int(width * 0.50), int(height * 0.50)),
            (int(width * 0.30), int(height * 0.70)),
            (int(width * 0.70), int(height * 0.70))
        ]

    def invalidate_reference(self):

        self.reference = None

        self.reference_window_size = None

        print("Geographic reference invalidated!")

    def capture_coordinates(self):

        coordinates = {}

        for index, (x, y) in enumerate(
            self.points, 1
        ):

            try:

                result = self.tile_info.get_tile_info(
                    x, y
                )

                coordinates[index] = (
                    result["latitude"],
                    result["longitude"]
                )

                print(
                    f"Point {index}: "
                    f"{coordinates[index]}"
                )

            except (ValueError, RuntimeError) as error:

                print(
                    f"Point {index} failed: {error}"
                )

        return coordinates

    def set_reference(self):

        # Remove previous reference
        self.reference = None

        self.reference_window_size = None

        # Activate game before reading window size
        self.tile_info.controller.activate()

        # Update reference points for current window size
        self.update_points()

        window_size = self.get_window_size()

        coordinates = self.capture_coordinates()

        # Verify that window size did not change
        if self.get_window_size() != window_size:

            print(
                "Window size changed during reference scan!"
            )

            return False

        # Require all reference points
        if len(coordinates) != len(self.points):

            print(
                "Incomplete geographic reference!"
            )

            return False

        self.reference = coordinates

        self.reference_window_size = window_size

        print(
            "\nReference points saved:",
            len(self.reference)
        )

        print(
            "Reference window size:",
            self.reference_window_size
        )

        return True

    def check_camera(self):

        # Verify that a complete reference exists
        if (
            not self.reference
            or len(self.reference) != len(self.points)
            or self.reference_window_size is None
        ):

            return {
                "status": "UNKNOWN",
                "reason": "No complete reference available"
            }

        # Check window size before scanning
        current_window_size = self.get_window_size()

        if current_window_size != self.reference_window_size:

            return {
                "status": "CHANGED",
                "reason": "Window size changed",
                "reference_window_size":
                    self.reference_window_size,
                "current_window_size":
                    current_window_size
            }

        # Capture current geographic coordinates
        current = self.capture_coordinates()

        # Check window size again after scanning
        if self.get_window_size() != self.reference_window_size:

            return {
                "status": "CHANGED",
                "reason": "Window size changed during scan"
            }

        matching = 0
        changed = 0
        missing = 0

        for index, coordinates in self.reference.items():

            if index not in current:

                missing += 1

            elif current[index] == coordinates:

                matching += 1

            else:

                changed += 1

        # Determine camera status
        if changed > 0:

            status = "CHANGED"
            reason = "Geographic coordinates changed"

        elif missing > 0:

            status = "UNKNOWN"
            reason = "Missing geographic coordinates"

        elif matching == len(self.points):

            status = "STABLE"
            reason = "All reference points match"

        else:

            status = "UNKNOWN"
            reason = "Incomplete camera verification"

        return {
            "status": status,
            "reason": reason,
            "matching": matching,
            "changed": changed,
            "missing": missing,
            "reference_points": len(self.reference)
        }


if __name__ == "__main__":

    tracker = GeographicCameraTracker()

    print("\nCreating geographic reference...")

    if not tracker.set_reference():

        print("Reference creation failed!")

        raise SystemExit(1)

    input(
        "\nKeep the camera unchanged "
        "and press Enter..."
    )

    print(tracker.check_camera())

    input(
        "\nMove the camera slightly "
        "and press Enter..."
    )

    print(tracker.check_camera())
