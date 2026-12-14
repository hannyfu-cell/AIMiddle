
import time
import pyautogui
import pygetwindow as gw

def activate_game():
    windows = [
        window for window in gw.getAllWindows()
        if "Plan B" in window.title
    ]

    if not windows:
        raise RuntimeError("Plan B window not found!")

    game = windows[0]
    game.activate()
    time.sleep(2)

    return game

if __name__ == "__main__":
    game = activate_game()

    print("Game activated!")
    print("Move mouse to game center...")

    center_x = game.left + game.width // 2
    center_y = game.top + game.height // 2

    pyautogui.moveTo(center_x, center_y, duration=0.5)

    print("Mouse moved!")

    # Test a harmless keyboard input
    pyautogui.press("shift")

    print("Keyboard input sent!")