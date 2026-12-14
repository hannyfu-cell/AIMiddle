
from game.tile_info import TileInfo
from game.zoom_calibrator import ZoomCalibrator
from game.geographic_camera_tracker import GeographicCameraTracker
from game.screen_model import ScreenModel
from game.screen_snapshot import ScreenSnapshot


class MapScanner:

    def __init__(self):

        self.tile_info = TileInfo()

        self.zoom_calibrator = ZoomCalibrator()

        self.camera_tracker = GeographicCameraTracker()

        self.screen_model = ScreenModel()

    def abort_scan(self, reason):

        print("\nScan aborted!")
        print("Reason:", reason)

        self.camera_tracker.invalidate_reference()

        self.screen_model.invalidate(reason)

        print("Current scan data discarded!")

        return {}

    def verify_camera(self):

        print("\n========== CAMERA CHECK ==========")

        result = self.camera_tracker.check_camera()

        print(result)

        if result["status"] != "STABLE":

            print("Camera verification failed!")

            return False

        print("Camera verification successful!")

        return True

    def get_tiles(self):

        return self.screen_model.get_tiles(
            self.camera_tracker
        )

    def get_status(self):

        return self.screen_model.get_status()

    def invalidate_screen_model(self, reason):

        self.camera_tracker.invalidate_reference()

        self.screen_model.invalidate(reason)

    def scan_region(
        self,
        start_x,
        start_y,
        end_x,
        end_y,
        step=25,
        check_interval=10
    ):

        self.screen_model.begin_scan()

        self.camera_tracker.invalidate_reference()

        try:

            return self._scan_region(
                start_x,
                start_y,
                end_x,
                end_y,
                step,
                check_interval
            )

        except KeyboardInterrupt:

            return self.abort_scan(
                "Scan interrupted by user"
            )

        except Exception as error:

            return self.abort_scan(
                f"{type(error).__name__}: {error}"
            )

    def _scan_region(
        self,
        start_x,
        start_y,
        end_x,
        end_y,
        step,
        check_interval
    ):

        print("Preparing map scan...")

        if step <= 0 or check_interval <= 0:

            return self.abort_scan(
                "Invalid scan configuration"
            )

        # Configure scan zoom
        success = self.zoom_calibrator.set_scan_zoom(
            steps_from_max=2
        )

        if not success:

            return self.abort_scan(
                "Zoom calibration failed"
            )

        # Create geographic reference
        print("\nCreating geographic reference...")

        if not self.camera_tracker.set_reference():

            return self.abort_scan(
                "Geographic reference creation failed"
            )

        # Validate scan region
        width, height = (
            self.camera_tracker.reference_window_size
        )

        if not (
            0 <= start_x <= end_x < width
            and 0 <= start_y <= end_y < height
        ):

            return self.abort_scan(
                "Scan region outside game window"
            )

        print("\nStarting map scan...")

        tiles = {}

        scanned_points = 0

        successful_points = 0

        failed_points = 0

        total_points = (
            len(range(start_x, end_x + 1, step))
            * len(range(start_y, end_y + 1, step))
        )

        print("Total scan points:", total_points)

        print("Camera check interval:", check_interval)

        for y in range(start_y, end_y + 1, step):

            for x in range(start_x, end_x + 1, step):

                # Check window size before every query
                if (
                    self.camera_tracker.get_window_size()
                    != self.camera_tracker.reference_window_size
                ):

                    return self.abort_scan(
                        "Window size changed during scan"
                    )

                scanned_points += 1

                print(
                    f"\nScanning ({x}, {y}) "
                    f"[{scanned_points}/{total_points}]"
                )

                try:

                    result = self.tile_info.get_tile_info(
                        x, y
                    )

                    latitude = result["latitude"]

                    longitude = result["longitude"]

                    tile_id = (
                        f"{latitude:.1f},{longitude:.1f}"
                    )

                    if tile_id not in tiles:

                        tiles[tile_id] = {

                            "latitude": latitude,

                            "longitude": longitude,

                            "screen_points": []

                        }

                        print(
                            "New tile discovered:",
                            tile_id
                        )

                    tiles[tile_id]["screen_points"].append({

                        "x": x,

                        "y": y

                    })

                    successful_points += 1

                except ValueError as error:

                    failed_points += 1

                    print("Recognition failed:", error)

                except RuntimeError as error:

                    return self.abort_scan(str(error))

                # Periodic camera verification
                if (
                    scanned_points % check_interval == 0
                    and scanned_points < total_points
                ):

                    if not self.verify_camera():

                        return self.abort_scan(
                            "Camera changed or became unknown"
                        )

        # Final verification and screen model update
        print("\nUpdating screen model...")

        if not self.screen_model.update(
            tiles,
            self.camera_tracker
        ):

            reason = self.screen_model.reason

            return self.abort_scan(
                reason or "Screen model update failed"
            )

        print("\n========== SCAN RESULTS ==========")

        print("Scanned points:", scanned_points)

        print("Successful points:", successful_points)

        print("Failed points:", failed_points)

        print("Unique tile IDs:", len(tiles))

        print(
            "Recognition success rate:",
            f"{successful_points / total_points * 100:.1f}%"
        )

        print("Map scan completed!")

        return tiles



if __name__ == "__main__":

    scanner = MapScanner()

    snapshot = ScreenSnapshot()

    print("\nInitial screen model status:")

    print(scanner.get_status())

    tiles = scanner.scan_region(

        start_x=919,

        start_y=469,

        end_x=1019,

        end_y=569,

        step=25,

        check_interval=10

    )

    print("\n========== SCREEN MODEL STATUS ==========")

    print(scanner.get_status())

    print("\nUnique tile IDs:", len(tiles))

    if tiles:

        try:

            print("\nCreating screen snapshot...")

            saved_snapshot = snapshot.save(scanner)

            print(
                "Snapshot type:",
                saved_snapshot["data_type"]
            )

            print(
                "Valid for live control:",
                saved_snapshot["valid_for_live_control"]
            )

            print(
                "Stored tiles:",
                saved_snapshot["tile_count"]
            )

        except (RuntimeError, OSError, ValueError) as error:

            print("Snapshot creation failed:", error)

    else:

        print(
            "No valid scan data. "
            "Existing data preserved."
        )

    print("\nFinal screen model status:")

    print(scanner.get_status())

