
import time
import pygetwindow as gw
import pyautogui
import mss
from PIL import Image


class GameController:

    def __init__(self):
        self.game = None
        self.find_game()

    def find_game(self):

        windows = [
            window for window in gw.getAllWindows()
            if window.title == "Plan B Terraform"
        ]

        if not windows:
            raise RuntimeError("Plan B window not found!")

        self.game = windows[0]

        print("Connected to:", self.game.title)

    def activate(self):

        # Restore the window if minimized
        if self.game.isMinimized:

            self.game.restore()

            time.sleep(0.5)

        # Skip activation if already active
        if self.game.isActive:

            return

        # Windows foreground activation workaround
        pyautogui.press("alt")

        self.game.activate()

        time.sleep(1.0)

        # Verify successful activation
        if not self.game.isActive:

            raise RuntimeError(
                "Game window could not be activated!"
            )

        print("Game window successfully activated!")

    def capture_screen(self):

        self.activate()

        region = {
            "left": self.game.left,
            "top": self.game.top,
            "width": self.game.width,
            "height": self.game.height
        }

        with mss.MSS() as sct:

            screenshot = sct.grab(region)

        return Image.frombytes(
            "RGB",
            screenshot.size,
            screenshot.rgb
        )

    def capture_region(self, x, y, width, height):

        self.activate()

        # Validate region dimensions
        if width <= 0 or height <= 0:

            raise ValueError(
                "Invalid capture region dimensions!"
            )

        # Validate region position
        if x < 0 or y < 0:

            raise ValueError(
                "Invalid capture region position!"
            )

        # Ensure region is inside the game window
        if (
            x + width > self.game.width
            or y + height > self.game.height
        ):

            raise ValueError(
                "Capture region outside game window!"
            )

        # Convert window coordinates to screen coordinates
        region = {
            "left": self.game.left + x,
            "top": self.game.top + y,
            "width": width,
            "height": height
        }

        # Capture only the requested region
        with mss.MSS() as sct:

            screenshot = sct.grab(region)

        return Image.frombytes(
            "RGB",
            screenshot.size,
            screenshot.rgb
        )

    def move_mouse(self, x, y):

        self.activate()

        screen_x = self.game.left + x
        screen_y = self.game.top + y

        pyautogui.moveTo(
            screen_x,
            screen_y,
            duration=0
        )

    def click(self, x, y, button="left"):

        self.activate()

        screen_x = self.game.left + x
        screen_y = self.game.top + y

        pyautogui.click(
            screen_x,
            screen_y,
            button=button
        )

        print(f"Clicked at ({x}, {y})")

    def press_key(self, key):

        self.activate()

        pyautogui.press(key)
