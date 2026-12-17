import json
import time

from pathlib import Path
from PIL import ImageDraw

from agents.middleware_client import MiddlewareClient
from agents.providers.gemini_provider import GeminiProvider
from agents.tool_registry import ToolRegistry
from agents.tool_definitions import ToolDefinitions


def main():

    client = MiddlewareClient()
    provider = None

    try:

        provider = GeminiProvider()
        registry = ToolRegistry(client)

        print("\n========== PROVIDER ==========")

        print(provider.get_info())

        print("\n========== MIDDLEWARE ==========")

        print(client.health())

        # ==========================================
        # SCREENSHOT
        # ==========================================

        image = client.get_screenshot()

        print("\n========== SCREENSHOT ==========")

        print(f"Width: {image.width}")
        print(f"Height: {image.height}")

        output_directory = Path("agent_debug")

        output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        image.save(
            output_directory / "integration_before.png"
        )

        # ==========================================
        # TOOL DEFINITIONS
        # ==========================================

        tools = [
            ToolDefinitions.get_definition("move_mouse")
        ]

        objective = """
        Locate the center of the research objective
        text at the top of the game screen.

        Move the mouse to that position.

        Do not click.

        Use the move_mouse tool.
        """

        # ==========================================
        # AI DECISION
        # ==========================================

        print("\n========== AI DECISION ==========")

        print("Waiting for Gemini...", flush=True)

        decision = provider.decide_action(
            image=image,
            objective=objective,
            tools=tools,
            history=[]
        )

        raw_decision = provider.last_raw_decision

        print("\n========== RAW DECISION ==========")

        print(
            json.dumps(
                raw_decision,
                indent=4
            )
        )

        print("\n========== CONVERTED DECISION ==========")

        print(
            json.dumps(
                decision,
                indent=4
            )
        )

        # ==========================================
        # VALIDATION
        # ==========================================

        if raw_decision["name"] != "move_mouse":
            raise RuntimeError("Unexpected raw tool!")

        if decision["name"] != "move_mouse":
            raise RuntimeError("Unexpected converted tool!")

        raw_arguments = raw_decision["arguments"]
        arguments = decision["arguments"]

        if set(raw_arguments) != {"x", "y"}:
            raise RuntimeError("Unexpected raw arguments!")

        if set(arguments) != {"x", "y"}:
            raise RuntimeError("Unexpected converted arguments!")

        nx = raw_arguments["x"]
        ny = raw_arguments["y"]

        x = arguments["x"]
        y = arguments["y"]

        expected_x = round(
            nx / 1000 * (image.width - 1)
        )

        expected_y = round(
            ny / 1000 * (image.height - 1)
        )

        if (x, y) != (expected_x, expected_y):
            raise RuntimeError(
                "Coordinate conversion mismatch!"
            )

        if not (
            0 <= x < image.width
            and 0 <= y < image.height
        ):
            raise RuntimeError(
                "Coordinates outside screenshot!"
            )

        print("\n========== VALIDATION ==========")

        print("Coordinate conversion: PASS")
        print("Screen bounds: PASS")

        # ==========================================
        # VISUALIZATION
        # ==========================================

        marked_image = image.copy()

        draw = ImageDraw.Draw(marked_image)

        draw.ellipse(
            (x - 20, y - 20, x + 20, y + 20),
            outline="lime",
            width=4
        )

        draw.line(
            (x - 30, y, x + 30, y),
            fill="lime",
            width=3
        )

        draw.line(
            (x, y - 30, x, y + 30),
            fill="lime",
            width=3
        )

        marked_image.save(
            output_directory / "integration_target.png"
        )

        # ==========================================
        # WINDOW SIZE CHECK
        # ==========================================

        current_image = client.get_screenshot()

        if current_image.size != image.size:
            raise RuntimeError(
                "Window size changed during AI decision!"
            )

        print("Window size check: PASS")

        # ==========================================
        # ACTION EXECUTION
        # ==========================================

        print("\n========== ACTION EXECUTION ==========")

        result = registry.execute(
            decision["name"],
            arguments
        )

        print(result)

        if not result.get("success"):
            raise RuntimeError("Action execution failed!")

        time.sleep(2)

        after_image = client.get_screenshot()

        after_image.save(
            output_directory / "integration_after.png"
        )

        # ==========================================
        # TOKEN USAGE
        # ==========================================

        print("\n========== TOKEN USAGE ==========")

        for key, value in provider.last_usage.items():
            print(f"{key}: {value}")

        # ==========================================
        # REPORT
        # ==========================================

        report = {
            "provider": provider.get_info(),
            "width": image.width,
            "height": image.height,
            "raw_decision": raw_decision,
            "converted_decision": decision,
            "execution": result,
            "usage": provider.last_usage,
            "conversion_verified": True,
            "target_verified": False
        }

        with open(
            output_directory / "integration_result.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("\nGemini coordinate integration test successful!")

    except KeyboardInterrupt:

        print("\nTest interrupted!")
        raise SystemExit(1)

    except Exception as error:

        print(f"\nERROR: {error}")
        raise SystemExit(1)

    finally:

        client.close()

        if provider is not None:
            provider.close()


if __name__ == "__main__":

    main()