
import unittest
import json

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

from agents.agent_loop import AgentLoop
from agents.api_recovery import APIRecovery


# ==========================================
# MOCK API ERROR
# ==========================================

class MockAPIError(Exception):

    def __init__(self, code, message="API error", headers=None):

        super().__init__(message)

        self.status_code = code
        self.headers = headers or {}


# ==========================================
# MOCK PROVIDER
# ==========================================

class RecoveryMockProvider:

    def __init__(self, responses):

        self.responses = list(responses)

        self.calls = 0

        self.received_images = []
        self.received_histories = []
        self.received_memories = []

        self.last_usage = None
        self.last_raw_decision = None

    def get_info(self):

        return {
            "provider": "RecoveryMockProvider",
            "model": "test-model"
        }

    def decide_action(
        self,
        image,
        objective,
        tools,
        history=None,
        memory=None
    ):

        self.calls += 1

        self.received_images.append(
            image.getpixel((0, 0))
        )

        self.received_histories.append(
            deepcopy(history)
        )

        self.received_memories.append(
            deepcopy(memory)
        )

        self.last_usage = None
        self.last_raw_decision = None

        if not self.responses:

            raise RuntimeError(
                "No mock responses remaining!"
            )

        response = self.responses.pop(0)

        if isinstance(response, Exception):

            raise response

        self.last_usage = {
            "input_tokens": 80,
            "output_tokens": 20,
            "total_tokens": 100
        }

        self.last_raw_decision = deepcopy(response)

        return deepcopy(response)


# ==========================================
# MOCK TOOL REGISTRY
# ==========================================

class RecoveryMockRegistry:

    def __init__(self):

        self.observations = 0
        self.executed_actions = []

        self.fail_execution = False
        self.fail_observation = False

    def execute(self, name, arguments=None):

        if name == "observe":

            if self.fail_observation:

                raise ConnectionError(
                    "Screenshot unavailable!"
                )

            self.observations += 1

            image = Image.new(
                "RGB",
                (320, 240),
                (self.observations % 256, 0, 0)
            )

            return {
                "success": True,
                "image": image
            }

        self.executed_actions.append({
            "name": name,
            "arguments": deepcopy(arguments)
        })

        if self.fail_execution:

            raise ConnectionError(
                "Game execution unconfirmed!"
            )

        return {
            "success": True,
            "action": name
        }


# ==========================================
# INTEGRATION TESTS
# ==========================================

class APIRecoveryIntegrationTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = TemporaryDirectory()

        self.addCleanup(
            self.temp_directory.cleanup
        )

        self.registry = RecoveryMockRegistry()

        self.tools = [
            {
                "name": "move_mouse",
                "description": "Move the mouse.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "integer"},
                        "y": {"type": "integer"}
                    },
                    "required": ["x", "y"]
                }
            }
        ]

        # Prevent real waiting during tests.

        self.sleep_patcher = patch(
            "time.sleep"
        )

        self.mock_sleep = self.sleep_patcher.start()

        self.addCleanup(
            self.sleep_patcher.stop
        )

    @staticmethod
    def move(x=100, y=100):

        return {
            "name": "move_mouse",
            "arguments": {
                "x": x,
                "y": y
            }
        }

    @staticmethod
    def finish():

        return {
            "name": "finish_task",
            "arguments": {
                "summary": "Task completed.",
                "evidence": "Mock observations."
            }
        }

    @staticmethod
    def remember():

        return {
            "name": "remember",
            "arguments": {
                "key": "factory",
                "value": json.dumps({
                    "quantity": 6,
                    "purpose": "Intermediate products"
                })
            }
        }

    def create_agent(
        self,
        responses,
        max_steps=5,
        max_retries=4,
        allow_memory=False
    ):

        self.provider = RecoveryMockProvider(
            responses
        )

        self.agent = AgentLoop(
            provider=self.provider,
            registry=self.registry,
            tools=self.tools,
            max_steps=max_steps,
            action_delay=0,
            request_delay=0,
            allow_completion=True,
            allow_memory=allow_memory,
            api_recovery=APIRecovery(
                max_retries=max_retries,
                jitter=0
            )
        )

        self.agent.output_directory = Path(
            self.temp_directory.name
        )

        return self.agent

    def run_agent(self):

        return self.agent.run(
            "Test API recovery."
        )

    # ==========================================
    # SUCCESSFUL RECOVERY
    # ==========================================

    def test_01_success_without_retry(self):

        self.create_agent([
            self.move(),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["api_request_attempts"], 2
        )

        self.assertEqual(
            report["api_retries"], 0
        )

        self.assertEqual(
            report["api_errors"], 0
        )

    def test_02_single_503_recovery(self):

        self.create_agent([
            MockAPIError(503),
            self.move(),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["api_request_attempts"], 3
        )

        self.assertEqual(
            report["api_errors"], 1
        )

        self.assertEqual(
            report["api_retries"], 1
        )

    def test_03_multiple_retries(self):

        self.create_agent([
            MockAPIError(503),
            MockAPIError(503),
            self.move(),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(
            report["api_request_attempts"], 4
        )

        self.assertEqual(
            report["api_retries"], 2
        )

        self.assertEqual(
            report["api_successful_requests"], 2
        )

        self.assertEqual(
            report["game_actions"], 1
        )

    def test_04_exponential_backoff(self):

        self.create_agent([
            MockAPIError(503),
            MockAPIError(503),
            self.finish()
        ])

        report = self.run_agent()

        delays = [
            attempt["recovery"]["delay_seconds"]
            for attempt in report["api_attempts"]
            if attempt["recovery"] is not None
        ]

        self.assertEqual(delays, [5, 10])

        self.mock_sleep.assert_any_call(5)
        self.mock_sleep.assert_any_call(10)

    def test_05_timeout_recovery(self):

        self.create_agent([
            TimeoutError("Timeout"),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(
            report["api_retries"], 1
        )

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

    def test_06_connection_error_recovery(self):

        self.create_agent([
            ConnectionError("Connection lost"),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(
            report["api_retries"], 1
        )

        self.assertEqual(
            report["api_attempts"][0]
            ["recovery"]["category"],
            "CONNECTION_ERROR"
        )

    def test_07_rate_limit_recovery(self):

        self.create_agent([
            MockAPIError(
                429,
                headers={"Retry-After": "20"}
            ),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(
            report["api_attempts"][0]
            ["recovery"]["delay_seconds"],
            20
        )

        self.mock_sleep.assert_any_call(20)

    # ==========================================
    # CONTROLLED FAILURE
    # ==========================================

    def test_08_retry_limit_reached(self):

        self.create_agent(
            [
                MockAPIError(503),
                MockAPIError(503),
                MockAPIError(503)
            ],
            max_retries=2
        )

        report = self.run_agent()

        self.assertEqual(report["status"], "FAILED")

        self.assertEqual(
            report["api_request_attempts"], 3
        )

        self.assertEqual(
            report["api_retries"], 2
        )

        self.assertEqual(
            report["api_attempts"][-1]
            ["recovery"]["reason"],
            "RETRY_LIMIT_REACHED"
        )

        self.assertEqual(report["game_actions"], 0)

    def test_09_permanent_error(self):

        self.create_agent([
            MockAPIError(401)
        ])

        report = self.run_agent()

        self.assertEqual(report["status"], "FAILED")

        self.assertEqual(
            report["api_request_attempts"], 1
        )

        self.assertEqual(
            report["api_retries"], 0
        )

        self.mock_sleep.assert_not_called()

    def test_10_permanent_quota(self):

        self.create_agent([
            MockAPIError(
                429,
                "insufficient_quota"
            )
        ])

        report = self.run_agent()

        self.assertEqual(
            report["api_attempts"][0]
            ["recovery"]["category"],
            "QUOTA_EXHAUSTED"
        )

        self.assertEqual(
            report["api_retries"], 0
        )

    def test_11_retry_after_exceeds_limit(self):

        self.create_agent([
            MockAPIError(
                429,
                headers={"Retry-After": "120"}
            )
        ])

        report = self.run_agent()

        self.assertEqual(
            report["api_attempts"][0]
            ["recovery"]["reason"],
            "RETRY_AFTER_EXCEEDS_LIMIT"
        )

        self.assertEqual(
            report["api_retries"], 0
        )

        self.mock_sleep.assert_not_called()

    def test_12_recovery_disabled(self):

        self.create_agent(
            [MockAPIError(503)],
            max_retries=0
        )

        report = self.run_agent()

        self.assertEqual(
            report["api_request_attempts"], 1
        )

        self.assertEqual(
            report["api_retries"], 0
        )

    # ==========================================
    # GAME ACTION SAFETY
    # ==========================================

    def test_13_no_duplicate_game_actions(self):

        self.create_agent([
            MockAPIError(503),
            MockAPIError(503),
            self.move(),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(
            len(self.registry.executed_actions), 1
        )

        self.assertEqual(
            report["game_actions"], 1
        )

    def test_14_execution_failure_not_retried(self):

        self.registry.fail_execution = True

        self.create_agent([
            self.move(),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(report["status"], "FAILED")

        self.assertEqual(
            self.provider.calls, 1
        )

        self.assertEqual(
            len(self.registry.executed_actions), 1
        )

        self.assertEqual(
            report["api_retries"], 0
        )

        self.assertEqual(
            report["history"][0]["status"],
            "EXECUTION_UNCONFIRMED"
        )

    def test_15_observation_failure_not_retried(self):

        self.registry.fail_observation = True

        self.create_agent([
            self.move()
        ])

        report = self.run_agent()

        self.assertEqual(report["status"], "FAILED")

        self.assertEqual(self.provider.calls, 0)

        self.assertEqual(
            report["api_request_attempts"], 0
        )

        self.assertEqual(
            report["api_retries"], 0
        )

    # ==========================================
    # OBSERVATION AND CONTEXT
    # ==========================================

    def test_16_fresh_screenshot_after_retry(self):

        self.create_agent([
            MockAPIError(503),
            self.finish()
        ])

        self.run_agent()

        images = self.provider.received_images

        self.assertEqual(len(images), 2)

        self.assertNotEqual(
            images[0],
            images[1]
        )

    def test_17_history_preserved(self):

        self.create_agent([
            self.move(),
            MockAPIError(503),
            self.finish()
        ])

        self.run_agent()

        histories = (
            self.provider.received_histories
        )

        self.assertEqual(
            len(histories[1]), 1
        )

        self.assertEqual(
            histories[1],
            histories[2]
        )

    def test_18_memory_preserved(self):

        self.create_agent(
            [
                self.remember(),
                MockAPIError(503),
                self.finish()
            ],
            allow_memory=True
        )

        report = self.run_agent()

        memories = (
            self.provider.received_memories
        )

        self.assertIn(
            "factory",
            memories[1]
        )

        self.assertEqual(
            memories[1],
            memories[2]
        )

        self.assertEqual(
            report["memory_entry_count"], 1
        )

    def test_19_retries_do_not_consume_steps(self):

        self.create_agent(
            [
                MockAPIError(503),
                MockAPIError(503),
                self.finish()
            ],
            max_steps=1
        )

        report = self.run_agent()

        self.assertEqual(
            report["completed_steps"], 1
        )

        self.assertEqual(
            report["api_request_attempts"], 3
        )

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

    def test_20_retry_counter_resets_per_step(self):

        self.create_agent(
            [
                MockAPIError(503),
                self.move(),
                MockAPIError(503),
                self.finish()
            ],
            max_retries=1
        )

        report = self.run_agent()

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["api_retries"], 2
        )

        self.assertEqual(
            [
                a["attempt"]
                for a in report["api_attempts"]
            ],
            [1, 2, 1, 2]
        )

    # ==========================================
    # BENCHMARKING AND REPORTS
    # ==========================================

    def test_21_token_accounting(self):

        self.create_agent([
            self.move(),
            MockAPIError(503),
            self.finish()
        ])

        report = self.run_agent()

        self.assertEqual(
            report["total_tokens"], 200
        )

        self.assertEqual(
            report["api_failed_attempt_usage_unknown"],
            1
        )

        self.assertIsNone(
            report["api_attempts"][1]["usage"]
        )

    def test_22_attempt_screenshots_saved(self):

        self.create_agent([
            MockAPIError(503),
            self.finish()
        ])

        self.run_agent()

        screenshots = list(
            Path(self.temp_directory.name).rglob(
                "step_001_attempt_*.png"
            )
        )

        self.assertEqual(
            len(screenshots), 2
        )

    def test_23_report_saved(self):

        self.create_agent([
            MockAPIError(503),
            self.finish()
        ])

        report = self.run_agent()

        files = list(
            Path(self.temp_directory.name).rglob(
                "report.json"
            )
        )

        self.assertEqual(len(files), 1)

        with open(
            files[0],
            encoding="utf-8"
        ) as file:

            saved = json.load(file)

        self.assertEqual(
            saved["api_attempts"],
            report["api_attempts"]
        )

        self.assertEqual(
            saved["api_retries"], 1
        )

    def test_24_statistics_reset_between_runs(self):

        self.create_agent([
            MockAPIError(503),
            self.finish()
        ])

        first_report = self.run_agent()

        self.provider.responses = [
            self.finish()
        ]

        second_report = self.run_agent()

        self.assertEqual(
            first_report["api_request_attempts"], 2
        )

        self.assertEqual(
            second_report["api_request_attempts"], 1
        )

        self.assertEqual(
            second_report["api_errors"], 0
        )

        self.assertEqual(
            second_report["api_retries"], 0
        )

    def test_25_full_recovery_scenario(self):

        self.create_agent(
            [
                self.move(),
                self.remember(),
                MockAPIError(503),
                MockAPIError(429),
                self.move(200, 150),
                self.finish()
            ],
            allow_memory=True
        )

        report = self.run_agent()

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["completed_steps"], 4
        )

        self.assertEqual(
            report["api_request_attempts"], 6
        )

        self.assertEqual(
            report["api_successful_requests"], 4
        )

        self.assertEqual(
            report["api_errors"], 2
        )

        self.assertEqual(
            report["api_retries"], 2
        )

        self.assertEqual(
            report["game_actions"], 2
        )

        self.assertEqual(
            report["memory_actions"], 1
        )

        self.assertEqual(
            report["memory_entry_count"], 1
        )

        self.assertEqual(
            report["total_tokens"], 400
        )

        self.assertFalse(
            report["completion"]["verified"]
        )


if __name__ == "__main__":

    unittest.main()
