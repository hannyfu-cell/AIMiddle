import json

from pathlib import Path

from agents.middleware_client import MiddlewareClient
from agents.providers.gemini_provider import GeminiProvider


def main():

    client = MiddlewareClient()
    provider = None

    try:

        provider = GeminiProvider()

        print("\n========== PROVIDER INFORMATION ==========")

        print(provider.get_info())

        # ==========================================
        # MIDDLEWARE CONNECTION
        # ==========================================

        print("\n========== MIDDLEWARE CONNECTION ==========")

        health = client.health()

        print(health)

        # ==========================================
        # SCREENSHOT CAPTURE
        # ==========================================

        print("\n========== SCREENSHOT CAPTURE ==========")

        image = client.get_screenshot()

        print(f"Width: {image.width}")
        print(f"Height: {image.height}")
        print(f"Mode: {image.mode}")

        output_directory = Path("agent_debug")

        output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        screenshot_path = (
            output_directory / "gemini_observation.png"
        )

        image.save(screenshot_path)

        print(f"Screenshot saved: {screenshot_path}")

        # ==========================================
        # AI ANALYSIS
        # ==========================================

        print("\n========== GEMINI IMAGE ANALYSIS ==========")

        prompt = """
        Analyze this screenshot of Plan B: Terraform.

        Answer the following questions:

        1. What is currently visible on the screen?

        2. Is the game showing a detailed terrain view
           or a planetary overview?

        3. Can you identify any buildings or
           infrastructure?

        4. Which user interface elements are visible?

        5. Can you identify any readable game statistics?

        6. Which possible player actions are visible?

        7. Which information cannot be reliably
           determined from this screenshot?

        Important:

        Small decorative terrain objects must not
        automatically be classified as resources.

        Do not invent information.

        Do not execute any actions.

        Answer in English.
        """

        print("Sending screenshot to Gemini...", flush=True)

        result = provider.analyze_image(
            image=image,
            prompt=prompt
        )

        # ==========================================
        # ANALYSIS RESULT
        # ==========================================

        print("\n========== AI ANALYSIS ==========")

        print(result["analysis"])

        # ==========================================
        # TOKEN USAGE
        # ==========================================

        print("\n========== TOKEN USAGE ==========")

        for key, value in result["usage"].items():

            print(f"{key}: {value}")

        # ==========================================
        # SAVE RESULT
        # ==========================================

        result["screenshot"] = str(screenshot_path)

        result["image_width"] = image.width

        result["image_height"] = image.height

        result_path = (
            output_directory / "gemini_analysis.json"
        )

        with open(
            result_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                result,
                file,
                indent=4,
                ensure_ascii=False
            )

        print(f"\nAnalysis saved: {result_path}")

        print("\nGemini vision test successful!")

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