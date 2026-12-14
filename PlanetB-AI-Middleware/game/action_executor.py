
import json

from datetime import datetime
from pathlib import Path

from game.game_controller import GameController


class ActionExecutor:

    CAMERA_KEYS = {"w", "a", "s", "d"}

    def __init__(self, map_scanner=None):

        self.controller = GameController()

        self.map_scanner = map_scanner

    def validate(self, action):

        action_type = action.get("action")

        if action_type in ["move_mouse", "click"]:

            if "x" not in action or "y" not in action:

                raise ValueError(
                    "Missing mouse coordinates"
                )

            x = action["x"]
            y = action["y"]

            if type(x) is not int or type(y) is not int:

                raise ValueError(
                    "Coordinates must be integers"
                )

            if not (0 <= x < self.controller.game.width):

                raise ValueError(
                    "X coordinate outside game window"
                )

            if not (0 <= y < self.controller.game.height):

                raise ValueError(
                    "Y coordinate outside game window"
                )

            if action_type == "click":

                if action.get("button", "left") not in [
                    "left", "right", "middle"
                ]:

                    raise ValueError(
                        "Invalid mouse button"
                    )

        elif action_type == "press_key":

            if (
                not isinstance(action.get("key"), str)
                or not action["key"].strip()
            ):

                raise ValueError(
                    "Missing or invalid key"
                )

        elif action_type != "capture_screen":

            raise ValueError(
                f"Unknown action: {action_type}"
            )

        return True

    def is_camera_action(self, action):

        action_type = action.get("action")

        if action_type == "press_key":

            key = action["key"].strip().lower()

            return key in self.CAMERA_KEYS

        return False

    def invalidate_screen_model(self, reason):

        if self.map_scanner is None:

            return False

        self.map_scanner.invalidate_screen_model(
            reason
        )

        return True

    def execute(self, action):

        self.validate(action)

        action_type = action.get("action")

        camera_action = self.is_camera_action(action)

        screen_model_invalidated = False

        # Invalidate before moving the camera
        if camera_action:

            key = action["key"].strip().lower()

            print("Camera action detected:", key)

            screen_model_invalidated = (
                self.invalidate_screen_model(
                    f"Camera movement: {key}"
                )
            )

        if action_type == "move_mouse":

            self.controller.move_mouse(
                action["x"],
                action["y"]
            )

        elif action_type == "click":

            self.controller.click(
                action["x"],
                action["y"],
                action.get("button", "left")
            )

        elif action_type == "press_key":

            self.controller.press_key(
                action["key"].strip().lower()
            )

        elif action_type == "capture_screen":

            image = self.controller.capture_screen()

            image.save("planet_b_screenshot.png")

        result = {

            "success": True,

            "action": action_type,

            "camera_action": camera_action,

            "screen_model_invalidated": (
                screen_model_invalidated
            )

        }

        self.log_action(action, result)

        return result

    def log_action(self, action, result):

        log_directory = (
            Path(__file__).parent.parent / "logs"
        )

        log_directory.mkdir(exist_ok=True)

        log_file = log_directory / "actions.jsonl"

        entry = {

            "timestamp": (
                datetime.now().astimezone().isoformat()
            ),

            "action": action,

            "result": result

        }

        with open(
            log_file,
            "a",
            encoding="utf-8"
        ) as file:

            file.write(json.dumps(entry) + "\n")


if __name__ == "__main__":

    executor = ActionExecutor()

    # Test 1: Valid mouse movement
    print("\nTest 1: Valid action")

    result = executor.execute({

        "action": "move_mouse",

        "x": 500,

        "y": 400

    })

    print(result)

    # Test 2: Invalid coordinates
    print("\nTest 2: Invalid coordinates")

    try:

        executor.execute({

            "action": "move_mouse",

            "x": 99999,

            "y": 400

        })

    except ValueError as error:

        print("Correctly rejected:", error)

    # Test 3: Unknown action
    print("\nTest 3: Unknown action")

    try:

        executor.execute({

            "action": "destroy_everything"

        })

    except ValueError as error:

        print("Correctly rejected:", error)

    # Test 4: Invalid mouse button
    print("\nTest 4: Invalid mouse button")

    try:

        executor.execute({

            "action": "click",

            "x": 500,

            "y": 400,

            "button": "invalid"

        })

    except ValueError as error:

        print("Correctly rejected:", error)

    # Test 5: Camera action detection
    print("\nTest 5: Camera action detection")

    for key in ["w", "a", "s", "d", "W", "A", "S", "D"]:

        detected = executor.is_camera_action({

            "action": "press_key",

            "key": key

        })

        print(f"Key {key}: {detected}")
