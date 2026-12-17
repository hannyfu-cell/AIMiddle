import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from agents.providers.gemini_provider import GeminiProvider


class VisualUnderstandingTest:

    def __init__(self):

        self.input_directory = Path(
            "agent_debug/visual_test"
        )

        self.test_images = [
            "step_001_after.png",
            "step_003_before.png",
            "step_006_after.png"
        ]

        self.results = []

        self.prompt = """
        Analyze this screenshot of Plan B: Terraform.

        Focus on the building toolbar at the bottom
        of the screen and the Transformation category.

        Answer the following questions:

        1. Is the Transformation menu open,
           closed, or unclear?

        2. How many building options are visible
           inside the Transformation menu?

        3. What available quantities are visible
           for these building options?

        4. Where are the building options located?

           Provide approximate center coordinates
           using normalized coordinates from 0 to 1000.

           X = 0 is the left edge.
           X = 1000 is the right edge.
           Y = 0 is the top edge.
           Y = 1000 is the bottom edge.

        5. Is a tooltip visible?
           If yes, what does it say?

        6. What would be the next useful action
           to investigate an individual building?

        7. Explain briefly why this action
           would be useful.

        Base your answers only on the screenshot.

        Distinguish the category button from the
        individual building options.

        Do not invent information.

        If something is obscured or unreadable,
        explicitly state that it is unclear.

        Answer in English.
        """

    def validate_files(self):

        for filename in self.test_images:

            path = self.input_directory / filename

            if not path.is_file():

                raise FileNotFoundError(
                    f"Test image not found: {path}"
                )

        print("All test images found!")

    def analyze_screenshot(self, provider, filename):

        path = self.input_directory / filename

        print("\n" + "=" * 60)
        print(f"Analyzing: {filename}")
        print("=" * 60)

        with Image.open(path) as source:

            image = source.convert("RGB")

        print(
            f"Image size: "
            f"{image.width} x {image.height}"
        )

        analysis = provider.analyze_image(
            image=image,
            prompt=self.prompt
        )

        usage = deepcopy(
            getattr(provider, "last_usage", None)
        )

        result = {
            "filename": filename,
            "width": image.width,
            "height": image.height,
            "analysis": analysis,
            "usage": usage
        }

        self.results.append(result)

        print("\nGemini analysis:")
        print(analysis)

        print("\nToken usage:")
        print(
            json.dumps(
                usage,
                indent=4
            )
        )

        return result

    def save_report(self, provider):

        total_tokens = sum(
            (result.get("usage") or {}).get(
                "total_tokens"
            ) or 0
            for result in self.results
        )

        report = {
            "test": "VISUAL_UNDERSTANDING",
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "provider": provider.get_info(),
            "prompt": self.prompt,
            "expected_images": len(self.test_images),
            "analyzed_images": len(self.results),
            "total_tokens": total_tokens,
            "verified": False,
            "results": self.results
        }

        report_path = (
            self.input_directory
            / "visual_understanding_report.json"
        )

        with report_path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("\n" + "=" * 60)
        print("VISUAL UNDERSTANDING TEST RESULT")
        print("=" * 60)

        print(
            f"Analyzed images: "
            f"{len(self.results)}"
            f"/{len(self.test_images)}"
        )

        print(f"Total tokens: {total_tokens}")
        print(f"Report saved: {report_path}")
        print("Independent verification required!")

        return report

    def run(self):

        self.results = []

        self.validate_files()

        provider = GeminiProvider()

        try:

            print("\nProvider information:")

            print(
                json.dumps(
                    provider.get_info(),
                    indent=4
                )
            )

            for filename in self.test_images:

                self.analyze_screenshot(
                    provider,
                    filename
                )

        finally:

            try:

                self.save_report(provider)

            finally:

                provider.close()


def main():

    test = VisualUnderstandingTest()

    test.run()


if __name__ == "__main__":

    main()