import time

from agents.middleware_client import MiddlewareClient

def main():

    client = MiddlewareClient()

    try:

        print("\n========== CONNECTION TEST ==========")

        print(client.health())

        # ==========================================
        # INITIAL OBSERVATION
        # ==========================================

        print("\n========== INITIAL OBSERVATION ==========")

        image = client.get_screenshot()

        width, height = image.size

        center_x = width // 2
        center_y = height // 2

        image.save("agent_before_action.png")

        print(f"Window size: {width} x {height}")
        print(f"Center: ({center_x}, {center_y})")

        # ==========================================
        # MOUSE CONTROL
        # ==========================================

        print("\n========== MOUSE CONTROL ==========")

        positions = [
            (int(width * 0.35), center_y),
            (int(width * 0.65), center_y),
            (center_x, center_y)
        ]

        for x, y in positions:

            result = client.move_mouse(x, y)

            print(f"Move mouse to ({x}, {y})")
            print(result)

            if result.get("success") is not True:

                raise RuntimeError(
                    "Mouse movement failed!"
                )

            time.sleep(1)

        # ==========================================
        # KEYBOARD CONTROL
        # ==========================================

        print("\n========== KEYBOARD CONTROL ==========")

        result = client.press_key("w")

        print(result)

        if result.get("success") is not True:

            raise RuntimeError(
                "Keyboard action failed!"
            )

        time.sleep(2)

        # ==========================================
        # OBSERVE RESULT
        # ==========================================

        print("\n========== OBSERVE RESULT ==========")

        image = client.get_screenshot()

        image.save("agent_after_action.png")

        print(
            "Screenshot saved: agent_after_action.png"
        )

        # ==========================================
        # MAP STATUS
        # ==========================================

        print("\n========== MAP STATUS ==========")

        print(client.get_map_status())

        print(
            "\nClient action test successful!"
        )

    except Exception as error:

        print(f"\nERROR: {error}")

        raise SystemExit(1)

    finally:

        client.close()

if __name__ == "__main__":

    main()