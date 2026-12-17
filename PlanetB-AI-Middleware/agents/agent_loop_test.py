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
            max_steps=3,
            action_delay=2,
            request_delay=5
        )

        objective = """
        Inspect three different user interface elements
        in Plan B: Terraform.

        First inspect the research objective at the top.

        Then inspect the population indicator
        in the top-right corner.

        Finally inspect the factory icon
        in the bottom toolbar.

        Move the mouse to each target.

        Use the previous action history to determine
        which target should be inspected next.

        Do not click.
        Do not repeat previously completed actions.
        """

        report = agent.run(objective)

        if report["status"] != "STEP_LIMIT_REACHED":
            raise RuntimeError("Agent loop failed!")

        if report["completed_steps"] != 3:
            raise RuntimeError("Incomplete agent run!")

        print("\nAgent loop test successful!")
        print("Target sequence requires visual verification!")

    finally:

        client.close()

        if provider is not None:
            provider.close()


if __name__ == "__main__":

    main()