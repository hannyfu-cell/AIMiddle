
import unittest
import tempfile

from copy import deepcopy
from pathlib import Path
from PIL import Image

from agents.agent_loop import AgentLoop


# ==========================================
# SIMULATED AI PROVIDER
# ==========================================

class MockProvider:

    def __init__(self, decisions):

        self.decisions = deepcopy(decisions)
        self.received_histories = []

        self.last_usage = None
        self.last_raw_decision = None

        self.calls = 0

    def get_info(self):

        return {
            "provider": "MockProvider",
            "model": "test-model"
        }

    def decide_action(
        self,
        image,
        objective,
        tools,
        history=None
    ):

        self.received_histories.append(
            deepcopy(history)
        )

        self.calls += 1

        if not self.decisions:

            raise RuntimeError(
                "No simulated decisions remaining!"
            )

        decision = self.decisions.pop(0)

        self.last_usage = {
            "input_tokens": 80,
            "output_tokens": 20,
            "total_tokens": 100
        }

        self.last_raw_decision = deepcopy(decision)

        return decision


# ==========================================
# SIMULATED TOOL REGISTRY
# ==========================================

class MockRegistry:

    def __init__(self, fail_execution=False):

        self.executed_actions = []
        self.fail_execution = fail_execution

        self.image = Image.new(
            "RGB",
            (1936, 1048),
            color="black"
        )

    def execute(self, name, arguments=None):

        if arguments is None:

            arguments = {}

        if name == "observe":

            return {
                "success": True,
                "image": self.image.copy()
            }

        self.executed_actions.append({
            "name": name,
            "arguments": deepcopy(arguments)
        })

        if self.fail_execution:

            raise RuntimeError(
                "Simulated execution failure!"
            )

        return {
            "success": True,
            "action": name
        }


# ==========================================
# SIMULATED CLICK RESTRICTION
# ==========================================

class RestrictedAgentLoop(AgentLoop):

    def validate_decision(self, decision, image):

        super().validate_decision(decision, image)

        if decision["name"] == "click":

            arguments = decision["arguments"]

            x = arguments["x"]
            y = arguments["y"]

            if not (
                0.40 <= x / image.width <= 0.435
                and 0.91 <= y / image.height <= 0.96
            ):

                raise ValueError(
                    "Click outside allowed menu area!"
                )

        return True


# ==========================================
# UNIT TESTS
# ==========================================

class AgentRecoveryTests(unittest.TestCase):

    INVALID_CLICK = {
        "name": "click",
        "arguments": {
            "x": 948,
            "y": 974,
            "button": "left"
        }
    }

    VALID_CLICK = {
        "name": "click",
        "arguments": {
            "x": 811,
            "y": 975,
            "button": "left"
        }
    }

    FINISH = {
        "name": "finish_task",
        "arguments": {
            "summary": "Test completed.",
            "evidence": "Simulated successful action."
        }
    }

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.temp_directory.cleanup
        )

    def create_agent(
        self,
        decisions,
        max_steps=10,
        fail_execution=False
    ):

        provider = MockProvider(decisions)

        registry = MockRegistry(
            fail_execution=fail_execution
        )

        agent = RestrictedAgentLoop(
            provider=provider,
            registry=registry,
            tools=[
                {"name": "click"}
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

    def test_invalid_action_blocked(self):

        agent, provider, registry = self.create_agent(
            [self.INVALID_CLICK],
            max_steps=1
        )

        report = agent.run("Test invalid click.")

        self.assertEqual(
            len(registry.executed_actions), 0
        )

        self.assertEqual(
            report["rejected_decisions"], 1
        )

    # ======================================
    # TEST 2
    # ======================================

    def test_successful_recovery(self):

        agent, provider, registry = self.create_agent([
            self.INVALID_CLICK,
            self.VALID_CLICK,
            self.FINISH
        ])

        report = agent.run("Test recovery.")

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["game_actions"], 1
        )

        self.assertEqual(
            registry.executed_actions,
            [self.VALID_CLICK]
        )

    # ======================================
    # TEST 3
    # ======================================

    def test_error_feedback(self):

        agent, provider, registry = self.create_agent([
            self.INVALID_CLICK,
            self.VALID_CLICK,
            self.FINISH
        ])

        agent.run("Test error feedback.")

        history = provider.received_histories[1]

        self.assertEqual(
            history[0]["status"],
            "REJECTED"
        )

        self.assertFalse(
            history[0]["executed"]
        )

        self.assertEqual(
            history[0]["error"],
            "Click outside allowed menu area!"
        )

    # ======================================
    # TEST 4
    # ======================================

    def test_rejection_limit(self):

        agent, provider, registry = self.create_agent([
            self.INVALID_CLICK,
            self.INVALID_CLICK,
            self.INVALID_CLICK,
            self.VALID_CLICK
        ])

        report = agent.run("Test rejection limit.")

        self.assertEqual(
            report["status"],
            "REJECTION_LIMIT_REACHED"
        )

        self.assertEqual(provider.calls, 3)

        self.assertEqual(
            report["rejected_decisions"], 3
        )

        self.assertEqual(
            report["game_actions"], 0
        )

    # ======================================
    # TEST 5
    # ======================================

    def test_rejection_counter_reset(self):

        agent, provider, registry = self.create_agent([
            self.INVALID_CLICK,
            self.INVALID_CLICK,
            self.VALID_CLICK,
            self.INVALID_CLICK,
            self.INVALID_CLICK,
            self.VALID_CLICK,
            self.FINISH
        ])

        report = agent.run("Test counter reset.")

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["rejected_decisions"], 4
        )

        self.assertEqual(
            report["game_actions"], 2
        )

    # ======================================
    # TEST 6
    # ======================================

    def test_token_tracking(self):

        agent, provider, registry = self.create_agent([
            self.INVALID_CLICK,
            self.VALID_CLICK,
            self.FINISH
        ])

        report = agent.run("Test token tracking.")

        self.assertEqual(
            report["total_tokens"], 300
        )

    # ======================================
    # TEST 7
    # ======================================

    def test_rejected_action_not_counted(self):

        agent, provider, registry = self.create_agent([
            self.INVALID_CLICK,
            self.VALID_CLICK,
            self.FINISH
        ])

        report = agent.run("Test action counter.")

        self.assertEqual(
            report["completed_steps"], 3
        )

        self.assertEqual(
            report["game_actions"], 1
        )

        self.assertEqual(
            report["rejected_decisions"], 1
        )

    # ======================================
    # TEST 8
    # ======================================

    def test_execution_failure_not_retried(self):

        agent, provider, registry = self.create_agent(
            [
                self.VALID_CLICK,
                self.VALID_CLICK
            ],
            fail_execution=True
        )

        report = agent.run("Test execution failure.")

        self.assertEqual(
            report["status"],
            "FAILED"
        )

        self.assertEqual(provider.calls, 1)

        self.assertEqual(
            len(registry.executed_actions), 1
        )

        self.assertEqual(
            report["game_actions"], 0
        )

        self.assertEqual(
            report["history"][0]["status"],
            "EXECUTION_UNCONFIRMED"
        )

        self.assertEqual(
            report["total_tokens"], 100
        )

    # ======================================
    # TEST 9
    # ======================================

    def test_finish_task_preserved(self):

        agent, provider, registry = self.create_agent([
            self.VALID_CLICK,
            self.FINISH
        ])

        report = agent.run("Test task completion.")

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertFalse(
            report["completion"]["verified"]
        )

        self.assertEqual(provider.calls, 2)

    # ======================================
    # TEST 10
    # ======================================

    def test_step_limit_includes_rejections(self):

        agent, provider, registry = self.create_agent(
            [
                self.INVALID_CLICK,
                self.INVALID_CLICK,
                self.VALID_CLICK
            ],
            max_steps=2
        )

        report = agent.run("Test step limit.")

        self.assertEqual(
            report["status"],
            "STEP_LIMIT_REACHED"
        )

        self.assertEqual(provider.calls, 2)

        self.assertEqual(
            report["game_actions"], 0
        )

        self.assertEqual(
            report["total_tokens"], 200
        )


if __name__ == "__main__":

    unittest.main()
