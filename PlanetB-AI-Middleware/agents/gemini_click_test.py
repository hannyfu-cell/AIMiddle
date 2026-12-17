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

        output_directory = Path("agent_debug")

        output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        print("\n========== PROVIDER ==========")

        print(provider.get_info())

        print("\n========== MIDDLEWARE ==========")

        print(client.health())

        # ==========================================
        # SCREENSHOT
        # ==========================================

        image = client.get_screenshot()

        image.save(
            output_directory / "click_before.png"
        )

        print("\n========== SCREENSHOT ==========")

        print(f"Width: {image.width}")
        print(f"Height: {image.height}")

        # ==========================================
        # AVAILABLE TOOLS
        # ==========================================

        tools = [
            ToolDefinitions.get_definition("click")
        ]

        objective = """
        Open the factory building menu.

        Locate the factory building icon in the
        bottom-center toolbar.

        The icon depicts a small industrial factory.

        Click the center of this icon using the
        left mouse button.

        Do not place any buildings.
        Do not click on the planetary terrain.
        Do not change the game speed.

        Perform exactly one click.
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

        decision_usage = provider.last_usage

        raw_decision = provider.last_raw_decision

        print("\n========== RAW DECISION ==========")

        print(json.dumps(raw_decision, indent=4))

        print("\n========== CONVERTED DECISION ==========")

        print(json.dumps(decision, indent=4))

        # ==========================================
        # ACTION VALIDATION
        # ==========================================

        if decision["name"] != "click":
            raise RuntimeError("Unexpected tool!")

        arguments = decision["arguments"]

        if set(arguments) != {"x", "y", "button"}:
            raise RuntimeError("Unexpected arguments!")

        x = arguments["x"]
        y = arguments["y"]
        button = arguments["button"]

        if type(x) is not int or type(y) is not int:
            raise RuntimeError("Invalid coordinates!")

        if button != "left":
            raise RuntimeError(
                "Only left clicks are allowed!"
            )

        if not (
            0 <= x < image.width
            and 0 <= y < image.height
        ):
            raise RuntimeError(
                "Coordinates outside screenshot!"
            )

        # Restrict this first click test to the
        # factory icon area visible in previous tests.

        relative_x = x / (image.width - 1)
        relative_y = y / (image.height - 1)

        if not (
            0.405 <= relative_x <= 0.435
            and 0.915 <= relative_y <= 0.950
        ):
            raise RuntimeError(
                "Target outside allowed factory icon area!"
            )

        print("\n========== VALIDATION ==========")

        print("Tool validation: PASS")
        print("Mouse button validation: PASS")
        print("Screen bounds: PASS")
        print("Allowed target area: PASS")

        # ==========================================
        # TARGET VISUALIZATION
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
            output_directory / "click_target.png"
        )

        # ==========================================
        # WINDOW SIZE CHECK
        # ==========================================

        current_image = client.get_screenshot()

        if current_image.size != image.size:
            raise RuntimeError(
                "Window size changed!"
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
            raise RuntimeError("Click execution failed!")

        time.sleep(2)

        # ==========================================
        # OBSERVE RESULT
        # ==========================================

        print("\n========== NEW OBSERVATION ==========")

        after_image = client.get_screenshot()

        after_image.save(
            output_directory / "click_after.png"
        )

        print("Screenshot after click saved!")

        # ==========================================
        # AI RESULT ANALYSIS
        # ==========================================

        print("\n========== AI RESULT ANALYSIS ==========")

        analysis = provider.analyze_image(
            image=after_image,
            prompt=(
                "Determine whether the factory building "
                "menu is currently open. "
                "Describe the visible menu and its options. "
                "If the menu is not visible or you are "
                "uncertain, explicitly say so. "
                "Do not invent buildings or resources."
            )
        )

        print(analysis["analysis"])

        # ==========================================
        # TOKEN USAGE
        # ==========================================

        print("\n========== DECISION TOKEN USAGE ==========")

        print(json.dumps(decision_usage, indent=4))

        print("\n========== ANALYSIS TOKEN USAGE ==========")

        print(json.dumps(analysis["usage"], indent=4))

        # ==========================================
        # REPORT
        # ==========================================

        report = {
            "provider": provider.get_info(),
            "objective": objective,
            "raw_decision": raw_decision,
            "converted_decision": decision,
            "execution": result,
            "decision_usage": decision_usage,
            "analysis": analysis,
            "menu_open_verified": False
        }

        with open(
            output_directory / "click_result.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("\nClick execution test successful!")
        print("Visual verification required!")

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