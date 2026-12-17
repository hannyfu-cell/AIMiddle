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

        print("\n========== PROVIDER INFORMATION ==========")

        print(provider.get_info())

        print("\n========== MIDDLEWARE CONNECTION ==========")

        print(client.health())

        # ==========================================
        # SCREENSHOT
        # ==========================================

        print("\n========== SCREENSHOT CAPTURE ==========")

        image = client.get_screenshot()

        print(f"Width: {image.width}")
        print(f"Height: {image.height}")

        output_directory = Path("agent_debug")

        output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        image.save(
            output_directory / "action_before.png"
        )

        # ==========================================
        # AVAILABLE TOOLS
        # ==========================================

        print("\n========== AVAILABLE TOOLS ==========")

        tools = [
            ToolDefinitions.get_definition("move_mouse")
        ]

        print(
            json.dumps(
                tools,
                indent=4
            )
        )

        # ==========================================
        # AI OBJECTIVE
        # ==========================================

        objective = """
        Locate the research objective panel
        at the top of the game screen.

        Move the mouse to the center of the
        research objective text.

        Use pixel coordinates relative to the
        original screenshot.

        Do not click.

        Select the move_mouse tool.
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

        print(
            json.dumps(
                decision,
                indent=4
            )
        )

        # ==========================================
        # ACTION VALIDATION
        # ==========================================

        print("\n========== ACTION VALIDATION ==========")

        tool_name = decision["name"]

        arguments = decision["arguments"]

        if tool_name != "move_mouse":

            raise RuntimeError(
                "Unexpected tool selected!"
            )

        if set(arguments.keys()) != {"x", "y"}:

            raise RuntimeError(
                "Unexpected tool parameters!"
            )

        x = arguments["x"]
        y = arguments["y"]

        if type(x) is not int or type(y) is not int:

            raise RuntimeError(
                "Coordinates must be integers!"
            )

        if not (
            0 <= x < image.width
            and 0 <= y < image.height
        ):

            raise RuntimeError(
                "Coordinates outside screenshot!"
            )

        print("Action validation: PASS")

        # ==========================================
        # VISUALIZE AI TARGET
        # ==========================================

        marked_image = image.copy()

        draw = ImageDraw.Draw(marked_image)

        radius = 20

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            outline="red",
            width=4
        )

        draw.line(
            (x - 30, y, x + 30, y),
            fill="red",
            width=3
        )

        draw.line(
            (x, y - 30, x, y + 30),
            fill="red",
            width=3
        )

        marked_image.save(
            output_directory / "action_target.png"
        )

        # ==========================================
        # ACTION EXECUTION
        # ==========================================

        print("\n========== ACTION EXECUTION ==========")

        result = registry.execute(
            tool_name,
            arguments
        )

        print(result)

        if not result.get("success"):

            raise RuntimeError(
                "Action execution failed!"
            )

        # ==========================================
        # RESULT OBSERVATION
        # ==========================================

        time.sleep(2)

        after_image = client.get_screenshot()

        after_image.save(
            output_directory / "action_after.png"
        )

        # ==========================================
        # TOKEN USAGE
        # ==========================================

        print("\n========== TOKEN USAGE ==========")

        for key, value in provider.last_usage.items():

            print(f"{key}: {value}")

        # ==========================================
        # SAVE TEST RESULT
        # ==========================================

        report = {
            "provider": provider.get_info(),
            "objective": objective.strip(),
            "decision": decision,
            "execution": result,
            "usage": provider.last_usage,
            "target_verified": False
        }

        with open(
            output_directory / "action_result.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("\nGemini action test successful!")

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