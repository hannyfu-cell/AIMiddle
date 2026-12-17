
import json

from agents.agent_loop import AgentLoop
from agents.api_recovery import APIRecovery
from agents.middleware_client import MiddlewareClient
from agents.providers.gemini_provider import GeminiProvider
from agents.tool_registry import ToolRegistry
from agents.tool_definitions import ToolDefinitions


class ExplorationAgentLoop(AgentLoop):

    def validate_decision(self, decision, image):

        super().validate_decision(decision, image)

        if decision["name"] == "click":

            arguments = decision["arguments"]

            if arguments.get("button") != "left":

                raise ValueError(
                    "Only left clicks are allowed!"
                )

            x = arguments["x"]
            y = arguments["y"]

            relative_x = x / image.width
            relative_y = y / image.height

            # Only allow clicks on the Transformation
            # category button in the bottom toolbar.

            if not (
                0.40 <= relative_x <= 0.435
                and 0.91 <= relative_y <= 0.96
            ):

                raise ValueError(
                    "Click outside allowed menu area!"
                )

        return True


def main():

    client = MiddlewareClient()
    provider = None

    try:

        provider = GeminiProvider()

        registry = ToolRegistry(client)

        tools = [
            ToolDefinitions.get_definition("move_mouse"),
            ToolDefinitions.get_definition("click"),
            ToolDefinitions.get_definition("wait")
        ]

        recovery = APIRecovery(
            max_retries=4,
            initial_delay=5,
            backoff_factor=2,
            max_delay=60,
            jitter=0.1
        )

        agent = ExplorationAgentLoop(
            provider=provider,
            registry=registry,
            tools=tools,
            max_steps=30,
            action_delay=2,
            request_delay=5,
            allow_completion=True,
            allow_memory=True,
            max_consecutive_rejections=3,
            max_mouse_repetitions=2,
            mouse_position_tolerance=10,
            api_recovery=recovery
        )

        objective = """
        Investigate the available buildings in the
        Transformation category of Plan B: Terraform.

        Identify the following information for each
        available building:

        - Building name
        - Available quantity
        - Building purpose

        ==========================================
        EXPLORATION
        ==========================================

        Use visual observations and tooltips.

        Determine the necessary actions yourself.

        Before clicking any user interface element,
        move the mouse over the intended target.

        Inspect the resulting tooltip to verify
        that the target is correct.

        Only click after the tooltip confirms
        that you have identified the intended element.

        If a click is rejected, do not repeat
        the same click.

        Investigate alternative targets by hovering
        and reading their tooltips.

        Use visual verification instead of guessing
        click coordinates.

        ==========================================
        WORKING MEMORY
        ==========================================

        You have access to working memory tools:

        - remember
        - recall
        - list_memories
        - forget

        After identifying a building, immediately
        store its observed information using remember.

        Use a unique memory key for each building.

        Store the building information as a JSON
        encoded string containing these fields:

        {
            "name": "observed building name",
            "quantity": 0,
            "purpose": "observed building purpose"
        }

        The example quantity is only a placeholder.
        Replace it with the actual observed quantity.

        Only store information supported by visual
        observations.

        Treat observed quantities as historical
        observations because the game continues running.

        Use the current working memory provided
        with each decision.

        Do not repeatedly recall or list information
        that is already present in your context.

        Do not repeatedly store identical information.

        ==========================================
        PROGRESS AND LOOP PREVENTION
        ==========================================

        Every action should contribute to the objective.

        If a tooltip is already visible, read it
        and store the information instead of moving
        the mouse to the same position again.

        Once a building has been investigated and
        stored in memory, investigate another building.

        Do not repeatedly inspect buildings that
        have already been documented.

        If a repeated action is rejected, inspect
        the current screenshot and working memory.

        Choose a different productive action.

        Only use wait when there is a specific
        reason to expect new visual information.

        ==========================================
        SAFETY RESTRICTIONS
        ==========================================

        You may click the Transformation category
        button to open or close its menu.

        Inspect individual buildings by hovering
        over their icons without clicking them.

        Do not select or construct buildings.
        Do not demolish buildings.
        Do not move the camera.
        Do not pause the game.

        ==========================================
        TASK COMPLETION
        ==========================================

        Before completing the investigation,
        verify that every visible building in
        the Transformation category has been
        investigated and documented in memory.

        Leave the Transformation menu closed
        after completing the investigation.

        Verify visually that the menu is closed.

        When the investigation is complete,
        call finish_task.

        Include all discovered building names,
        observed quantities and purposes in
        your summary and evidence.

        Use the information stored in working
        memory to prepare your final summary.

        Do not invent missing information.
        Do not claim completion prematurely.

        Once all completion conditions are met,
        finish the task instead of continuing
        to explore.
        """

        report = agent.run(objective)

        print("\n========== EXPLORATION RESULT ==========")

        print(f"Status: {report['status']}")
        print(f"Completed steps: {report['completed_steps']}")
        print(f"Game actions: {report['game_actions']}")
        print(f"Memory actions: {report['memory_actions']}")
        print(f"Memory entries: {report['memory_entry_count']}")
        print(f"Rejected decisions: {report['rejected_decisions']}")

        print("\n========== API STATISTICS ==========")

        print(f"API attempts: {report['api_request_attempts']}")
        print(f"Successful requests: {report['api_successful_requests']}")
        print(f"API errors: {report['api_errors']}")
        print(f"API retries: {report['api_retries']}")
        print(f"Recovery wait: {report['api_recovery_wait_seconds']}s")
        print(f"Total known tokens: {report['total_tokens']}")
        print(f"Duration: {report['duration_seconds']}s")

        print("\n========== WORKING MEMORY ==========")

        print(
            json.dumps(
                report["working_memory"]["entries"],
                indent=4,
                ensure_ascii=False
            )
        )

        if report["status"] != "OBJECTIVE_REPORTED_COMPLETE":

            print("\nInvestigation incomplete.")
            print(f"Error: {report['error']}")

            raise RuntimeError(
                "Agent did not complete the investigation!"
            )

        completion = report["completion"]

        print("\n========== TASK COMPLETION ==========")

        print("\nSummary:")
        print(completion["summary"])

        print("\nEvidence:")
        print(completion["evidence"])

        print("\nVerified:")
        print(completion["verified"])

        print("\nAutonomous exploration test completed!")
        print("Independent verification required!")

    finally:

        client.close()

        if provider is not None:

            provider.close()


if __name__ == "__main__":

    main()
