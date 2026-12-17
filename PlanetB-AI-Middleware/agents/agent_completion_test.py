
from agents.agent_loop import AgentLoop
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

        tools = [
            ToolDefinitions.get_definition("move_mouse"),
            ToolDefinitions.get_definition("wait")
        ]

        agent = AgentLoop(
            provider=provider,
            registry=registry,
            tools=tools,
            max_steps=10,
            action_delay=2,
            request_delay=5,
            allow_completion=True
        )

        objective = """
        Inspect three different user interface elements
        in Plan B: Terraform.

        First inspect the research objective at the top.

        Then inspect the population indicator
        in the top-right corner.

        Finally inspect the factory icon
        in the bottom toolbar.

        Move the mouse to each target and inspect
        the resulting tooltip.

        Use the previous action history and current
        observation to determine your progress.

        Do not click.
        Do not repeat completed actions unnecessarily.

        When all three targets have been inspected,
        call finish_task with a summary and evidence.

        Do not continue performing actions after
        completing the objective.

        Do not claim completion prematurely.
        """

        report = agent.run(objective)

        if report["status"] != "OBJECTIVE_REPORTED_COMPLETE":

            raise RuntimeError(
                "Agent did not report task completion!"
            )

        if report["game_actions"] < 3:

            raise RuntimeError(
                "Agent reported completion prematurely!"
            )

        if report["completed_steps"] >= report["max_steps"]:

            raise RuntimeError(
                "Early termination was not demonstrated!"
            )

        if report["completion"]["verified"] is not False:

            raise RuntimeError(
                "Completion must not be automatically verified!"
            )

        print("\n========== COMPLETION TEST ==========")

        print("Automatic termination: PASS")
        print("Minimum action count: PASS")
        print("Early termination: PASS")
        print("Unverified completion status: PASS")

        print("\nAgent completion test successful!")
        print("Objective verification still required!")

    finally:

        client.close()

        if provider is not None:

            provider.close()


if __name__ == "__main__":

    main()
