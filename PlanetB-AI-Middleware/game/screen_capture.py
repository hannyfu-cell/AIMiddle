
import time
import pygetwindow as gw
import mss
from PIL import Image

def capture_game():
    # Find Plan B window
    game_windows = [
        window for window in gw.getAllWindows()
        if "Plan B" in window.title
    ]

    if not game_windows:
        raise RuntimeError("Plan B window not found!")

    game = game_windows[0]

    # Activate game
    game.activate()
    time.sleep(1)

    # Capture window
    region = {
        "left": game.left,
        "top": game.top,
        "width": game.width,
        "height": game.height
    }

    with mss.mss() as sct:
        screenshot = sct.grab(region)

        image = Image.frombytes(
            "RGB",
            screenshot.size,
            screenshot.rgb
        )

    return image

if __name__ == "__main__":
    image = capture_game()
    image.save("planet_b_screenshot.png")

    print("Game screenshot captured successfully!")
    print("Resolution:", image.size)