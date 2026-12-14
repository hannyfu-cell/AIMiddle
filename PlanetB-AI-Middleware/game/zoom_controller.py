
import time
import pyautogui

from game.game_controller import GameController
from game.view_detector import ViewDetector


class ZoomController:

    def __init__(self):

        self.controller = GameController()
        self.view_detector = ViewDetector()

    def zoom_in(self, steps=1):

        self.controller.activate()

        pyautogui.scroll(steps)

        time.sleep(1.0)

    def zoom_out(self, steps=1):

        self.controller.activate()

        pyautogui.scroll(-steps)

        time.sleep(1.0)

    def center_mouse(self):

        game = self.controller.game

        center_x = game.width // 2
        center_y = game.height // 2

        self.controller.move_mouse(
            center_x,
            center_y
        )

    def ensure_detail_view(self, max_attempts=10):

        self.center_mouse()

        for attempt in range(max_attempts + 1):

            view = self.view_detector.detect_view()

            print(
                f"Attempt {attempt}/{max_attempts}: "
                f"{view['view']}"
            )

            if view["view"] == "DETAIL_VIEW":

                print("Detail view reached!")

                return True

            if attempt == max_attempts:
                break

            print("Zooming in...")

            self.zoom_in(1)

        print("Failed to reach detail view!")

        return False


if __name__ == "__main__":

    zoom = ZoomController()

    success = zoom.ensure_detail_view()

    print("\nSuccess:", success)
