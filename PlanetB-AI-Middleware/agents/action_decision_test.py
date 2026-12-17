
import json

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from agents.providers.gemini_provider import GeminiProvider
from agents.tool_definitions import ToolDefinitions
from agents.memory_tools import MemoryTools
from agents.task_completion import TaskCompletion


class ActionDecisionTest:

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

        self.tools = [
            ToolDefinitions.get_definition("move_mouse"),
            ToolDefinitions.get_definition("click"),
            ToolDefinitions.get_definition("wait")
        ]

        self.tools.extend(
            MemoryTools.get_definitions()
        )

        self.tools.append(
            TaskCompletion.get_definition()
        )

        self.objective = """
        Investigate the available buildings in the
        Transformation category of Plan B: Terraform.

        Identify the following information for each
        available building:

        - Building name
        - Available quantity
        - Building purpose

        Use visual observations and tooltips.

        Determine the necessary actions yourself.

        Before clicking any user interface element,
        move the mouse over the intended target.

        Inspect the resulting tooltip to verify
        that the target is correct.

        Only click after the tooltip confirms
        that you have identified the intended element.

        You may click the Transformation category
        button to open or close its menu.

        Inspect individual buildings by hovering
        over their icons without clicking them.

        After identifying a building, store its
        observed name, quantity and purpose using
        the remember tool.

        Use working memory to avoid repeating
        completed investigations.

        Do not repeatedly inspect the same target.

        Do not select or construct buildings.
        Do not demolish buildings.
        Do not move the camera.
        Do not pause the game.

        Leave the Transformation menu closed
        after completing the investigation.

        Call finish_task only when all buildings
        have been investigated and documented.

        Do not invent missing information.
        Do not claim completion prematurely.
        """

    def validate_files(self):

        for filename in self.test_images:

            path = self.input_directory / filename

            if not path.is_file():

                raise FileNotFoundError(
                    f"Test image not found: {path}"
                )

        print("All test images found!")

    def evaluate_coordinates(self, decision, image):

        name = decision.get("name")

        if name not in ("move_mouse", "click"):

            return None

        arguments = decision["arguments"]

        x = arguments.get("x")
        y = arguments.get("y")

        valid = (
            type(x) is int
            and type(y) is int
            and 0 <= x < image.width
            and 0 <= y < image.height
        )

        if not valid:

            return {
                "valid": False,
                "x": x,
                "y": y
            }

        return {
            "valid": True,
            "pixel_x": x,
            "pixel_y": y,
            "normalized_x": round(
                x / (image.width - 1) * 1000
            ),
            "normalized_y": round(
                y / (image.height - 1) * 1000
            )
        }

    def save_decision_preview(
        self,
        image,
        filename,
        coordinates
    ):

        if not coordinates:

            return None

        if not coordinates["valid"]:

            return None

        from PIL import ImageDraw

        preview = image.copy()

        draw = ImageDraw.Draw(preview)

        x = coordinates["pixel_x"]
        y = coordinates["pixel_y"]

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

        output_path = (
            self.input_directory
            / f"{Path(filename).stem}_decision.png"
        )

        preview.save(output_path)

        return str(output_path)

    def test_screenshot(self, provider, filename):

        print("\n" + "=" * 60)
        print(f"Testing: {filename}")
        print("=" * 60)

        path = self.input_directory / filename

        with Image.open(path) as source:

            image = source.convert("RGB")

        print(
            f"Image size: "
            f"{image.width} x {image.height}"
        )

        # Every screenshot is an independent test.
        # No previous decisions or memories are provided.

        decision = provider.decide_action(
            image=image,
            objective=self.objective,
            tools=deepcopy(self.tools),
            history=[],
            memory={}
        )

        usage = deepcopy(
            getattr(provider, "last_usage", None)
        )

        raw_decision = deepcopy(
            getattr(
                provider,
                "last_raw_decision",
                None
            )
        )

        coordinates = self.evaluate_coordinates(
            decision,
            image
        )

        preview_path = self.save_decision_preview(
            image,
            filename,
            coordinates
        )

        result = {
            "filename": filename,
            "width": image.width,
            "height": image.height,
            "decision": decision,
            "raw_decision": raw_decision,
            "coordinates": coordinates,
            "preview": preview_path,
            "executed": False,
            "usage": usage
        }

        self.results.append(result)

        print("\nRaw decision:")

        print(
            json.dumps(
                raw_decision,
                indent=4
            )
        )

        print("\nConverted decision:")

        print(
            json.dumps(
                decision,
                indent=4
            )
        )

        print("\nCoordinates:")

        print(
            json.dumps(
                coordinates,
                indent=4
            )
        )

        print("\nToken usage:")

        print(
            json.dumps(
                usage,
                indent=4
            )
        )

        print("\nAction executed: NO")

        if preview_path:

            print(f"Preview saved: {preview_path}")

        return result

    def save_report(self, provider):

        total_tokens = sum(
            (result.get("usage") or {}).get(
                "total_tokens"
            ) or 0
            for result in self.results
        )

        report = {
            "test": "ACTION_DECISION",
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "provider": provider.get_info(),
            "objective": self.objective,
            "tools": self.tools,
            "expected_images": len(self.test_images),
            "analyzed_images": len(self.results),
            "total_tokens": total_tokens,
            "executed_actions": 0,
            "verified": False,
            "results": self.results
        }

        report_path = (
            self.input_directory
            / "action_decision_report.json"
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
        print("ACTION DECISION TEST RESULT")
        print("=" * 60)

        print(
            f"Analyzed images: "
            f"{len(self.results)}"
            f"/{len(self.test_images)}"
        )

        print(f"Total tokens: {total_tokens}")
        print("Executed game actions: 0")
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

                self.test_screenshot(
                    provider,
                    filename
                )

        finally:

            try:

                self.save_report(provider)

            finally:

                provider.close()


def main():

    test = ActionDecisionTest()

    test.run()


if __name__ == "__main__":

    main()
