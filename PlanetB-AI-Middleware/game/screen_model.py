
from copy import deepcopy
from datetime import datetime, timezone


class ScreenModel:

    def __init__(self):

        self.status = "INVALID"

        self.tiles = {}

        self.window_size = None

        self.camera_reference = None

        self.created_at = None

        self.reason = "No scan available"

    def begin_scan(self):

        self.invalidate("New scan started")

        self.status = "SCANNING"

        print("Screen model: SCANNING")

    def invalidate(self, reason):

        self.status = "INVALID"

        self.tiles = {}

        self.window_size = None

        self.camera_reference = None

        self.created_at = None

        self.reason = reason

        print("Screen model: INVALID")

        print("Reason:", reason)

    def update(self, tiles, camera_tracker):

        if self.status != "SCANNING":

            self.invalidate("No active scan")

            return False

        if not tiles:

            self.invalidate("No tile data available")

            return False

        if (
            not camera_tracker.reference
            or camera_tracker.reference_window_size is None
        ):

            self.invalidate("No valid camera reference")

            return False

        result = camera_tracker.check_camera()

        if result["status"] != "STABLE":

            self.invalidate("Camera verification failed")

            return False

        self.tiles = deepcopy(tiles)

        self.window_size = (
            camera_tracker.reference_window_size
        )

        self.camera_reference = deepcopy(
            camera_tracker.reference
        )

        self.created_at = datetime.now(
            timezone.utc
        ).isoformat()

        self.status = "VALID"

        self.reason = None

        print("Screen model: VALID")

        print("Stored tiles:", len(self.tiles))

        return True

    def is_valid(self, camera_tracker):

        if self.status != "VALID":

            return False

        if (
            camera_tracker.reference
            != self.camera_reference
        ):

            self.invalidate("Camera reference changed")

            return False

        if (
            camera_tracker.get_window_size()
            != self.window_size
        ):

            self.invalidate("Window size changed")

            return False

        result = camera_tracker.check_camera()

        if result["status"] != "STABLE":

            self.invalidate(
                f"Camera status: {result['status']}"
            )

            return False

        return True

    def get_tiles(self, camera_tracker):

        if not self.is_valid(camera_tracker):

            raise RuntimeError(
                "Screen model is not valid!"
            )

        return deepcopy(self.tiles)

    def get_status(self):

        return {

            "status": self.status,

            "tile_count": len(self.tiles),

            "window_size": self.window_size,

            "created_at": self.created_at,

            "reason": self.reason

        }
