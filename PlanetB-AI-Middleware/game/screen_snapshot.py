
import json
import os

from pathlib import Path
from datetime import datetime, timezone


class ScreenSnapshot:

    def __init__(
        self,
        filename="scanned_tiles.json"
    ):

        self.path = Path(filename)

    def save(self, scanner):

        # Request verified screen data
        tiles = scanner.get_tiles()

        status = scanner.get_status()

        snapshot = {

            "schema_version": 1,

            "data_type": "SCREEN_SNAPSHOT",

            "valid_for_live_control": False,

            "created_at": status["created_at"],

            "saved_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "window_size": status["window_size"],

            "camera_reference": (
                scanner.screen_model.camera_reference
            ),

            "tile_count": len(tiles),

            "warning": (
                "Historical screen data. "
                "Do not use for live game control."
            ),

            "tiles": tiles

        }

        # Write temporary file first
        temporary_path = self.path.with_suffix(
            self.path.suffix + ".tmp"
        )

        try:

            with open(
                temporary_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    snapshot,
                    file,
                    indent=4
                )

            # Replace existing snapshot
            os.replace(
                temporary_path,
                self.path
            )

        finally:

            if temporary_path.exists():

                temporary_path.unlink()

        print("Screen snapshot saved:", self.path)

        return snapshot

    def load(self):

        with open(
            self.path,
            "r",
            encoding="utf-8"
        ) as file:

            snapshot = json.load(file)

        if not isinstance(snapshot, dict):

            raise ValueError(
                "Invalid snapshot format!"
            )

        if snapshot.get("schema_version") != 1:

            raise ValueError(
                "Unsupported snapshot version!"
            )

        if snapshot.get("data_type") != "SCREEN_SNAPSHOT":

            raise ValueError(
                "Invalid snapshot type!"
            )

        if snapshot.get("valid_for_live_control") is not False:

            raise ValueError(
                "Unsafe snapshot!"
            )

        return snapshot
