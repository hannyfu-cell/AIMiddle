
import unittest
import tempfile

from pathlib import Path

from agents.agent_loop import AgentLoop
from agents.tool_definitions import ToolDefinitions

from agents.agent_recovery_test import (
    MockProvider,
    MockRegistry
)


class LoopIntegrationTests(unittest.TestCase):

    FINISH = {
        "name": "finish_task",
        "arguments": {
            "summary": "Test completed.",
            "evidence": "Simulated successful recovery."
        }
    }

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.temp_directory.cleanup
        )

    @staticmethod
    def move(x=896, y=892):

        return {
            "name": "move_mouse",
            "arguments": {
                "x": x,
                "y": y
            }
        }

    def create_agent(self, decisions, max_steps=15):

        provider = MockProvider(decisions)

        registry = MockRegistry()

        agent = AgentLoop(
            provider=provider,
            registry=registry,
            tools=[
                ToolDefinitions.get_definition("move_mouse")
            ],
            max_steps=max_steps,
            action_delay=0,
            request_delay=0,
            allow_completion=True,
            max_consecutive_rejections=3
        )

        agent.output_directory = Path(
            self.temp_directory.name
        )

        return agent, provider, registry

    # ======================================
    # TEST 1
    # ======================================

    def test_identical_movements_blocked(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.move(),
            self.move()
        ], max_steps=3)

        report = agent.run("Test identical movements.")

        self.assertEqual(
            report["game_actions"], 2
        )

        self.assertEqual(
            report["rejected_decisions"], 1
        )

        self.assertEqual(
            len(registry.executed_actions), 2
        )

        self.assertEqual(
            report["history"][2]["status"],
            "REJECTED"
        )

    # ======================================
    # TEST 2
    # ======================================

    def test_similar_movements_blocked(self):

        agent, provider, registry = self.create_agent([
            self.move(896, 892),
            self.move(899, 894),
            self.move(901, 895)
        ], max_steps=3)

        report = agent.run("Test similar movements.")

        self.assertEqual(
            report["game_actions"], 2
        )

        self.assertEqual(
            report["rejected_decisions"], 1
        )

        self.assertEqual(
            len(registry.executed_actions), 2
        )

    # ======================================
    # TEST 3
    # ======================================

    def test_loop_feedback_to_provider(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.move(),
            self.move(),
            self.FINISH
        ])

        report = agent.run("Test loop feedback.")

        history = provider.received_histories[3]

        rejection = history[2]

        self.assertEqual(
            rejection["status"],
            "REJECTED"
        )

        self.assertFalse(
            rejection["executed"]
        )

        self.assertIn(
            "Loop detected",
            rejection["error"]
        )

    # ======================================
    # TEST 4
    # ======================================

    def test_successful_loop_recovery(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.move(),
            self.move(),
            self.move(899, 894),
            self.move(811, 975),
            self.FINISH
        ])

        report = agent.run("Test successful recovery.")

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["completed_steps"], 6
        )

        self.assertEqual(
            report["rejected_decisions"], 2
        )

        self.assertEqual(
            report["game_actions"], 3
        )

        self.assertEqual(
            registry.executed_actions,
            [
                self.move(),
                self.move(),
                self.move(811, 975)
            ]
        )

        self.assertFalse(
            report["completion"]["verified"]
        )

    # ======================================
    # TEST 5
    # ======================================

    def test_persistent_loop_aborted(self):

        agent, provider, registry = self.create_agent(
            [self.move() for _ in range(10)]
        )

        report = agent.run("Test persistent loop.")

        self.assertEqual(
            report["status"],
            "REJECTION_LIMIT_REACHED"
        )

        self.assertEqual(
            report["completed_steps"], 5
        )

        self.assertEqual(
            report["rejected_decisions"], 3
        )

        self.assertEqual(
            report["game_actions"], 2
        )

        self.assertEqual(provider.calls, 5)

        self.assertEqual(
            len(registry.executed_actions), 2
        )

    # ======================================
    # TEST 6
    # ======================================

    def test_loop_token_tracking(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.move(),
            self.move(),
            self.move(899, 894),
            self.move(811, 975),
            self.FINISH
        ])

        report = agent.run("Test token tracking.")

        self.assertEqual(
            report["total_tokens"], 600
        )

        self.assertEqual(provider.calls, 6)

        self.assertEqual(
            report["rejected_decisions"], 2
        )

    # ======================================
    # TEST 7
    # ======================================

    def test_rejection_counter_reset(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.move(),

            self.move(),
            self.move(),

            self.move(811, 975),
            self.move(811, 975),

            self.move(811, 975),
            self.move(811, 975),

            self.move(500, 500),

            self.FINISH
        ])

        report = agent.run("Test rejection counter reset.")

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["rejected_decisions"], 4
        )

        self.assertEqual(
            report["game_actions"], 5
        )

        self.assertEqual(
            report["completed_steps"], 10
        )

    # ======================================
    # TEST 8
    # ======================================

    def test_history_reset_between_runs(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.move(),
            self.FINISH,

            self.move(),
            self.FINISH
        ])

        first_report = agent.run("First run.")

        self.assertEqual(
            first_report["game_actions"], 2
        )

        second_report = agent.run("Second run.")

        self.assertEqual(
            second_report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            second_report["game_actions"], 1
        )

        self.assertEqual(
            second_report["rejected_decisions"], 0
        )

        self.assertEqual(
            second_report["completed_steps"], 2
        )

        self.assertEqual(
            second_report["total_tokens"], 200
        )

        self.assertEqual(
            provider.received_histories[3], []
        )


if __name__ == "__main__":

    unittest.main()
