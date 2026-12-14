import time
import math

from agents.middleware_client import MiddlewareClient


class ToolRegistry:

    ALLOWED_KEYS = {
        "w",
        "a",
        "s",
        "d",
        "esc"
    }

    MAX_WAIT_SECONDS = 30

    def __init__(self, client):

        self.client = client

        self.tools = {
            "observe": self.observe,
            "move_mouse": self.move_mouse,
            "click": self.click,
            "press_key": self.press_key,
            "wait": self.wait
        }

    # ==========================================
    # TOOL EXECUTION
    # ==========================================

    def execute(self, tool_name, arguments=None):

        if arguments is None:

            arguments = {}

        if not isinstance(arguments, dict):

            raise ValueError(
                "Tool arguments must be a dictionary!"
            )

        if tool_name not in self.tools:

            raise ValueError(
                f"Unknown tool: {tool_name}"
            )

        print(f"\nExecuting tool: {tool_name}")
        print(f"Arguments: {arguments}")

        result = self.tools[tool_name](
            **arguments
        )

        return result

    # ==========================================
    # VALIDATION
    # ==========================================

    def validate_coordinates(self, x, y):

        if type(x) is not int or type(y) is not int:

            raise ValueError(
                "Coordinates must be integers!"
            )

        if x < 0 or y < 0:

            raise ValueError(
                "Coordinates must not be negative!"
            )

    # ==========================================
    # OBSERVATION
    # ==========================================

    def observe(self):

        image = self.client.get_screenshot()

        return {
            "success": True,
            "tool": "observe",
            "width": image.width,
            "height": image.height,
            "image": image
        }

    # ==========================================
    # MOUSE CONTROL
    # ==========================================

    def move_mouse(self, x, y):

        self.validate_coordinates(x, y)

        return self.client.move_mouse(x, y)

    def click(self, x, y, button="left"):

        self.validate_coordinates(x, y)

        if button not in {"left", "right"}:

            raise ValueError(
                "Unsupported mouse button!"
            )

        return self.client.click(
            x,
            y,
            button
        )

    # ==========================================
    # KEYBOARD CONTROL
    # ==========================================

    def press_key(self, key):

        if not isinstance(key, str):

            raise ValueError(
                "Key must be a string!"
            )

        key = key.strip().lower()

        if key not in self.ALLOWED_KEYS:

            raise ValueError(
                f"Key not allowed: {key}"
            )

        return self.client.press_key(key)

    # ==========================================
    # WAIT
    # ==========================================

    def wait(self, seconds):

        if type(seconds) not in (int, float):

            raise ValueError(
                "Wait duration must be numeric!"
            )

        if not math.isfinite(seconds):

            raise ValueError(
                "Wait duration must be finite!"
            )

        if not 0 <= seconds <= self.MAX_WAIT_SECONDS:

            raise ValueError(
                "Wait duration outside allowed range!"
            )

        time.sleep(seconds)

        return {
            "success": True,
            "tool": "wait",
            "seconds": seconds
        }

    # ==========================================
    # AVAILABLE TOOLS
    # ==========================================

    def get_available_tools(self):

        return list(self.tools.keys())


if __name__ == "__main__":

    client = MiddlewareClient()

    registry = ToolRegistry(client)

    try:

        print("\n========== AVAILABLE TOOLS ==========")

        for tool in registry.get_available_tools():

            print(tool)

        print("\n========== OBSERVATION ==========")

        observation = registry.execute("observe")

        print(
            f"Image size: "
            f"{observation['width']} x "
            f"{observation['height']}"
        )

        observation["image"].save(
            "tool_observation.png"
        )

        print("\n========== MOUSE TOOL ==========")

        result = registry.execute(
            "move_mouse",
            {
                "x": observation["width"] // 2,
                "y": observation["height"] // 2
            }
        )

        print(result)

        if result.get("success") is not True:

            raise RuntimeError(
                "Mouse tool failed!"
            )

        print("\n========== WAIT TOOL ==========")

        result = registry.execute(
            "wait",
            {"seconds": 2}
        )

        print(result)

        print("\n========== INVALID TOOL TEST ==========")

        try:

            registry.execute(
                "destroy_everything"
            )

        except ValueError as error:

            print(f"Correctly rejected: {error}")

        else:

            raise RuntimeError(
                "Invalid tool was not rejected!"
            )

        print("\n========== INVALID KEY TEST ==========")

        try:

            registry.execute(
                "press_key",
                {"key": "win"}
            )

        except ValueError as error:

            print(f"Correctly rejected: {error}")

        else:

            raise RuntimeError(
                "Invalid key was not rejected!"
            )

        print("\nTool registry test successful!")

    finally:

        client.close()