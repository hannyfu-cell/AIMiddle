
import time
import pygetwindow as gw
import mss
from PIL import Image

# Find Plan B
game_windows = [
    window for window in gw.getAllWindows()
    if "Plan B" in window.title
]

if not game_windows:
    print("Plan B window not found!")
    exit()

game = game_windows[0]

# Activate game window
print("Activating:", game.title)
game.activate()

# Give Windows time to switch windows
time.sleep(2)

print("Capturing game...")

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

    image.save("planet_b_screenshot.png")

print("Screenshot saved!")
