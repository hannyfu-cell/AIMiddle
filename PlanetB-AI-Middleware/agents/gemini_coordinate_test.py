import json

from pathlib import Path
from PIL import ImageDraw

from agents.middleware_client import MiddlewareClient
from agents.providers.gemini_provider import GeminiProvider


def main():

    client = MiddlewareClient()
    provider = None

    try:

        provider = GeminiProvider()

        image = client.get_screenshot()

        print("\n========== SCREENSHOT ==========")

        print(f"Width: {image.width}")
        print(f"Height: {image.height}")

        tools = [
            {
                "name": "locate_target",
                "description": (
                    "Locate a visual target using normalized "
                    "coordinates between 0 and 1000."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "x": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": 1000,
                            "description": "Normalized horizontal coordinate."
                        },
                        "y": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": 1000,
                            "description": "Normalized vertical coordinate."
                        }
                    },
                    "required": ["x", "y"],
                    "additionalProperties": False
                }
            }
        ]

        objective = """
        Locate the center of the research objective text
        at the top of the game screen.

        Return NORMALIZED coordinates, NOT pixel coordinates.

        Top-left corner: (0, 0)
        Bottom-right corner: (1000, 1000)
        Screen center: (500, 500)

        Normalize both axes independently.

        Use the locate_target tool.
        """

        print("\n========== AI DECISION ==========")

        # Use a direct request because the existing
        # decide_action method instructs the model
        # to return pixel coordinates.

        from google.genai import types

        response = provider.client.models.generate_content(
            model=provider.model,
            contents=[
                objective,
                provider.encode_image(image)
            ],
            config=types.GenerateContentConfig(
                tools=provider.convert_tools(tools),
                tool_config=types.ToolConfig(
                    function_calling_config=(
                        types.FunctionCallingConfig(
                            mode="ANY"
                        )
                    )
                ),
                automatic_function_calling=(
                    types.AutomaticFunctionCallingConfig(
                        disable=True
                    )
                )
            )
        )

        provider.validate_response(response)

        calls = response.function_calls or []

        if len(calls) != 1:

            raise RuntimeError(
                "Expected exactly one tool call!"
            )

        if calls[0].name != "locate_target":

            raise RuntimeError("Unexpected tool!")

        arguments = dict(calls[0].args or {})

        print(json.dumps(arguments, indent=4))

        nx = arguments["x"]
        ny = arguments["y"]

        if type(nx) is not int or type(ny) is not int:

            raise RuntimeError("Invalid coordinate type!")

        if not (0 <= nx <= 1000 and 0 <= ny <= 1000):

            raise RuntimeError("Invalid normalized coordinates!")

        # ==========================================
        # COORDINATE CONVERSION
        # ==========================================

        x = round(nx / 1000 * (image.width - 1))
        y = round(ny / 1000 * (image.height - 1))

        print("\n========== COORDINATE CONVERSION ==========")

        print(f"Normalized: ({nx}, {ny})")
        print(f"Pixel: ({x}, {y})")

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

        output_directory = Path("agent_debug")

        output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        path = output_directory / "normalized_target.png"

        marked_image.save(path)

        print(f"\nTarget image saved: {path}")

        print("\nCoordinate test successful!")

    finally:

        client.close()

        if provider is not None:

            provider.close()


if __name__ == "__main__":

    main()