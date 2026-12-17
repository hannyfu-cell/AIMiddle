import json
import time

from pathlib import Path
from PIL import ImageDraw

from google.genai import types

from agents.middleware_client import MiddlewareClient
from agents.providers.gemini_provider import GeminiProvider


TARGETS = [
    "Center of the research objective text",
    "Center of the population number in the top-right panel",
    "Information icon in the bottom-left menu",
    "Planet or globe icon in the bottom-left menu",
    "Factory building icon in the bottom toolbar",
    "Bulldozer icon at the right end of the bottom toolbar"
]


def locate_target(provider, image, target):

    tools = [
        {
            "name": "locate_target",
            "description": (
                "Locate a target using normalized coordinates."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": 1000
                    },
                    "y": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": 1000
                    }
                },
                "required": ["x", "y"],
                "additionalProperties": False
            }
        }
    ]

    prompt = f"""
    Locate the following target:

    {target}

    Return the center of the target.

    Use NORMALIZED coordinates, NOT pixels.

    Top-left: (0, 0)
    Bottom-right: (1000, 1000)
    Screen center: (500, 500)

    Normalize both axes independently.

    Use the locate_target tool.
    """

    start = time.perf_counter()

    response = provider.client.models.generate_content(
        model=provider.model,
        contents=[
            prompt,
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

    duration = time.perf_counter() - start

    usage = provider.record_usage(
        response,
        duration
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

    if set(arguments.keys()) != {"x", "y"}:
        raise RuntimeError("Unexpected arguments!")

    nx = arguments["x"]
    ny = arguments["y"]

    if type(nx) is not int or type(ny) is not int:
        raise RuntimeError("Invalid coordinate type!")

    if not (0 <= nx <= 1000 and 0 <= ny <= 1000):
        raise RuntimeError("Coordinates outside range!")

    x = round(nx / 1000 * (image.width - 1))
    y = round(ny / 1000 * (image.height - 1))

    return {
        "target": target,
        "normalized": {
            "x": nx,
            "y": ny
        },
        "pixel": {
            "x": x,
            "y": y
        },
        "usage": usage,
        "target_verified": False
    }


def draw_target(draw, x, y, number):

    radius = 15

    draw.ellipse(
        (
            x - radius,
            y - radius,
            x + radius,
            y + radius
        ),
        outline="lime",
        width=3
    )

    draw.line(
        (x - 22, y, x + 22, y),
        fill="lime",
        width=2
    )

    draw.line(
        (x, y - 22, x, y + 22),
        fill="lime",
        width=2
    )

    draw.text(
        (max(0, x - 10), max(0, y - 38)),
        str(number),
        fill="white",
        stroke_width=2,
        stroke_fill="black"
    )


def main():

    client = MiddlewareClient()
    provider = None

    try:

        provider = GeminiProvider()

        print("\n========== SCREENSHOT ==========")

        image = client.get_screenshot()

        print(f"Width: {image.width}")
        print(f"Height: {image.height}")

        output_directory = Path("agent_debug")

        output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        image.save(
            output_directory / "multi_coordinate_original.png"
        )

        marked_image = image.copy()

        draw = ImageDraw.Draw(marked_image)

        results = []

        for number, target in enumerate(TARGETS, start=1):

            print(
                f"\n========== TARGET {number} =========="
            )

            print(target, flush=True)

            try:

                result = locate_target(
                    provider,
                    image,
                    target
                )

                result["number"] = number
                result["success"] = True

                results.append(result)

                print(
                    "Normalized:",
                    result["normalized"]
                )

                print(
                    "Pixel:",
                    result["pixel"]
                )

                draw_target(
                    draw,
                    result["pixel"]["x"],
                    result["pixel"]["y"],
                    number
                )

            except Exception as error:

                print(f"ERROR: {error}")

                results.append({
                    "number": number,
                    "target": target,
                    "success": False,
                    "error": str(error)
                })

            # Reduce request frequency.
            if number < len(TARGETS):
                time.sleep(5)

        marked_image.save(
            output_directory / "multi_coordinate_targets.png"
        )

        successful = sum(
            result["success"]
            for result in results
        )

        total_tokens = sum(
            result.get("usage", {}).get("total_tokens") or 0
            for result in results
        )

        report = {
            "provider": provider.get_info(),
            "width": image.width,
            "height": image.height,
            "target_count": len(TARGETS),
            "successful_requests": successful,
            "total_tokens": total_tokens,
            "results": results
        }

        with open(
            output_directory / "multi_coordinate_results.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("\n========== TEST SUMMARY ==========")

        print(
            f"Successful requests: "
            f"{successful}/{len(TARGETS)}"
        )

        print(f"Total tokens: {total_tokens}")

        print("Visual verification required!")

        print(
            "\nMulti-coordinate test completed!"
        )

    finally:

        client.close()

        if provider is not None:
            provider.close()


if __name__ == "__main__":

    main()