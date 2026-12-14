
import time
import cv2
import numpy as np

from pathlib import Path

from game.game_controller import GameController
from game.digit_recognition import DigitRecognition

class TileInfo:

    def __init__(self, debug=False):

        self.debug = debug

        self.controller = GameController()

        self.recognition = DigitRecognition(
            debug=debug
        )

    def get_tile_info(self, x, y):

        # Move mouse to requested position
        self.controller.move_mouse(x, y)

        # Wait for information bar
        time.sleep(0.5)

        # Get current window dimensions
        width = self.controller.game.width
        height = self.controller.game.height

        # Calculate coordinate information region
        region_x = 0
        region_y = int(height * 0.96)

        region_width = int(width * 0.145)
        region_height = height - region_y

        # Capture only the coordinate information region
        tile_info = self.controller.capture_region(
            region_x,
            region_y,
            region_width,
            region_height
        )

        # Enlarge image
        tile_info = tile_info.resize((
            tile_info.width * 4,
            tile_info.height * 4
        ))

        # Convert image to HSV
        rgb = np.array(tile_info.convert("RGB"))

        hsv = cv2.cvtColor(
            rgb,
            cv2.COLOR_RGB2HSV
        )

        # Isolate yellow characters
        lower_yellow = np.array([20, 70, 100])
        upper_yellow = np.array([40, 255, 255])

        mask = cv2.inRange(
            hsv,
            lower_yellow,
            upper_yellow
        )

        processed = cv2.bitwise_not(mask)

        # Save debug images only when enabled
        if self.debug:

            debug_dir = Path("scan_debug")
            debug_dir.mkdir(exist_ok=True)

            # Save individual debug images
            tile_info.save(
                debug_dir / f"tile_{x}_{y}_original.png"
            )

            cv2.imwrite(
                str(
                    debug_dir /
                    f"tile_{x}_{y}_processed.png"
                ),
                processed
            )

            # Keep latest images for template extraction
            tile_info.save("tile_info.png")

            cv2.imwrite(
                "tile_info_processed.png",
                processed
            )

        # Recognize coordinates
        text = self.recognition.recognize_image(
            processed
        )

        coordinates = self.recognition.parse_coordinates(
            text
        )

        return {
            "screen_x": x,
            "screen_y": y,
            "latitude": coordinates["latitude"],
            "longitude": coordinates["longitude"]
        }

if __name__ == "__main__":

    tile_info = TileInfo(debug=True)

    result = tile_info.get_tile_info(969, 519)

    print("Tile information:", result)