
import unittest
import tempfile
import json

from copy import deepcopy
from pathlib import Path

from agents.agent_loop import AgentLoop
from agents.tool_definitions import ToolDefinitions

from agents.agent_recovery_test import (
    MockProvider,
    MockRegistry
)


class MemoryMockProvider(MockProvider):

    def __init__(self, decisions):

        super().__init__(decisions)

        self.received_memories = []
        self.received_tools = []

    def decide_action(
        self,
        image,
        objective,
        tools,
        history=None,
        memory=None
    ):

        self.received_memories.append(
            deepcopy(memory)
        )

        self.received_tools.append(
            deepcopy(tools)
        )

        return super().decide_action(
            image=image,
            objective=objective,
            tools=tools,
            history=history
        )


class MemoryIntegrationTests(unittest.TestCase):

    FACTORY = {
        "name": "Factory",
        "quantity": 6,
        "purpose": "Creates intermediate products."
    }

    ASSEMBLY = {
        "name": "Assembly Plant",
        "quantity": 4,
        "purpose": "Creates finished products."
    }

    FINISH = {
        "name": "finish_task",
        "arguments": {
            "summary": "Investigation completed.",
            "evidence": "Simulated building observations."
        }
    }

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.temp_directory.cleanup
        )

    @staticmethod
    def move(x=811, y=892):

        return {
            "name": "move_mouse",
            "arguments": {"x": x, "y": y}
        }

    @staticmethod
    def remember(key, value):

        return {
            "name": "remember",
            "arguments": {
                "key": key,
                "value": json.dumps(value)
            }
        }

    @staticmethod
    def recall(key):

        return {
            "name": "recall",
            "arguments": {"key": key}
        }

    @staticmethod
    def forget(key):

        return {
            "name": "forget",
            "arguments": {"key": key}
        }

    @staticmethod
    def list_memories():

        return {
            "name": "list_memories",
            "arguments": {}
        }

    def create_agent(
        self,
        decisions,
        allow_memory=True,
        max_steps=20
    ):

        provider = MemoryMockProvider(decisions)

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
            allow_memory=allow_memory
        )

        agent.output_directory = Path(
            self.temp_directory.name
        )

        return agent, provider, registry

    # ======================================
    # MEMORY AVAILABILITY
    # ======================================

    def test_01_memory_tools_available(self):

        agent, provider, registry = self.create_agent([
            self.FINISH
        ])

        agent.run("Test memory tools.")

        names = {
            tool["name"]
            for tool in provider.received_tools[0]
        }

        self.assertTrue({
            "remember",
            "recall",
            "list_memories",
            "forget"
        }.issubset(names))

    def test_02_memory_disabled(self):

        agent, provider, registry = self.create_agent(
            [
                self.remember("factory", self.FACTORY),
                self.FINISH
            ],
            allow_memory=False
        )

        report = agent.run("Test disabled memory.")

        self.assertEqual(
            report["rejected_decisions"], 1
        )

        self.assertEqual(
            report["memory_actions"], 0
        )

        self.assertIsNone(
            provider.received_memories[0]
        )

        names = {
            tool["name"]
            for tool in provider.received_tools[0]
        }

        self.assertNotIn("remember", names)

    # ======================================
    # MEMORY OPERATIONS
    # ======================================

    def test_03_remember(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.FINISH
        ])

        report = agent.run("Test remember.")

        self.assertEqual(
            report["memory_actions"], 1
        )

        self.assertEqual(
            report["working_memory"]["entries"][
                "factory"
            ]["value"],
            self.FACTORY
        )

    def test_04_memory_context_to_provider(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.remember("assembly", self.ASSEMBLY),
            self.FINISH
        ])

        agent.run("Test memory context.")

        self.assertEqual(
            provider.received_memories[0], {}
        )

        self.assertEqual(
            provider.received_memories[1][
                "factory"
            ]["value"],
            self.FACTORY
        )

        self.assertEqual(
            provider.received_memories[2][
                "assembly"
            ]["value"],
            self.ASSEMBLY
        )

        self.assertIn(
            "factory",
            provider.received_memories[2]
        )

    def test_05_recall(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.recall("factory"),
            self.FINISH
        ])

        report = agent.run("Test recall.")

        self.assertEqual(
            report["history"][1]["result"][
                "entry"
            ]["value"],
            self.FACTORY
        )

        self.assertEqual(
            report["memory_actions"], 2
        )

    def test_06_list_memories(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.remember("assembly", self.ASSEMBLY),
            self.list_memories(),
            self.FINISH
        ])

        report = agent.run("Test list memories.")

        result = report["history"][2]["result"]

        self.assertEqual(
            set(result["entries"]),
            {"factory", "assembly"}
        )

    def test_07_forget(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.forget("factory"),
            self.FINISH
        ])

        report = agent.run("Test forget.")

        self.assertEqual(
            report["memory_entry_count"], 0
        )

        self.assertEqual(
            provider.received_memories[2], {}
        )

    def test_08_update(self):

        updated = {
            **self.FACTORY,
            "quantity": 8
        }

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.remember("factory", updated),
            self.FINISH
        ])

        report = agent.run("Test update.")

        self.assertEqual(
            report["memory_entry_count"], 1
        )

        self.assertEqual(
            provider.received_memories[2][
                "factory"
            ]["value"],
            updated
        )

    # ======================================
    # ACTION CLASSIFICATION
    # ======================================

    def test_09_separate_action_counters(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.remember("factory", self.FACTORY),
            self.move(896, 892),
            self.remember("assembly", self.ASSEMBLY),
            self.FINISH
        ])

        report = agent.run("Test action counters.")

        self.assertEqual(
            report["game_actions"], 2
        )

        self.assertEqual(
            report["memory_actions"], 2
        )

        self.assertEqual(
            report["completed_steps"], 5
        )

        self.assertEqual(
            registry.executed_actions,
            [
                self.move(),
                self.move(896, 892)
            ]
        )

    def test_10_memory_action_status(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.FINISH
        ])

        report = agent.run("Test memory status.")

        self.assertEqual(
            report["history"][0]["status"],
            "MEMORY_EXECUTED"
        )

        self.assertEqual(
            report["game_actions"], 0
        )

    # ======================================
    # ERROR RECOVERY
    # ======================================

    def test_11_missing_memory_recovery(self):

        agent, provider, registry = self.create_agent([
            self.recall("missing"),
            self.remember("factory", self.FACTORY),
            self.FINISH
        ])

        report = agent.run("Test memory recovery.")

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["rejected_decisions"], 1
        )

        self.assertIn(
            "Memory entry not found",
            provider.received_histories[1][0]["error"]
        )

    def test_12_invalid_json_recovery(self):

        invalid = {
            "name": "remember",
            "arguments": {
                "key": "factory",
                "value": "{invalid JSON}"
            }
        }

        agent, provider, registry = self.create_agent([
            invalid,
            self.remember("factory", self.FACTORY),
            self.FINISH
        ])

        report = agent.run("Test invalid JSON.")

        self.assertEqual(
            report["rejected_decisions"], 1
        )

        self.assertEqual(
            report["memory_actions"], 1
        )

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

    def test_13_rejection_limit(self):

        agent, provider, registry = self.create_agent([
            self.recall("missing"),
            self.recall("missing"),
            self.recall("missing"),
            self.FINISH
        ])

        report = agent.run("Test rejection limit.")

        self.assertEqual(
            report["status"],
            "REJECTION_LIMIT_REACHED"
        )

        self.assertEqual(provider.calls, 3)

        self.assertEqual(
            report["memory_actions"], 0
        )

    # ======================================
    # LOOP DETECTION
    # ======================================

    def test_14_memory_does_not_bypass_loop_detection(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.remember("factory", self.FACTORY),
            self.move(),
            self.list_memories(),
            self.move(),
            self.FINISH
        ])

        report = agent.run("Test loop protection.")

        self.assertEqual(
            report["game_actions"], 2
        )

        self.assertEqual(
            report["memory_actions"], 2
        )

        self.assertEqual(
            report["rejected_decisions"], 1
        )

        self.assertIn(
            "Loop detected",
            report["history"][4]["error"]
        )

    # ======================================
    # REPORT AND RUN MANAGEMENT
    # ======================================

    def test_15_token_tracking(self):

        agent, provider, registry = self.create_agent([
            self.move(),
            self.remember("factory", self.FACTORY),
            self.recall("missing"),
            self.FINISH
        ])

        report = agent.run("Test token tracking.")

        self.assertEqual(
            report["total_tokens"], 400
        )

    def test_16_memory_export(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.FINISH
        ])

        report = agent.run("Test memory export.")

        exported = report["working_memory"]

        self.assertEqual(
            exported["schema_version"], 1
        )

        self.assertEqual(
            exported["data_type"],
            "WORKING_MEMORY"
        )

        self.assertEqual(
            exported["status"]["entry_count"], 1
        )

        files = list(
            Path(self.temp_directory.name).rglob(
                "report.json"
            )
        )

        self.assertEqual(len(files), 1)

        saved = json.loads(
            files[0].read_text(encoding="utf-8")
        )

        self.assertEqual(
            saved["working_memory"], exported
        )

    def test_17_memory_reset_between_runs(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.FINISH,
            self.FINISH
        ])

        first = agent.run("First task.")

        self.assertEqual(
            first["memory_entry_count"], 1
        )

        second = agent.run("Second task.")

        self.assertEqual(
            second["memory_entry_count"], 0
        )

        self.assertEqual(
            second["memory_actions"], 0
        )

        self.assertEqual(
            provider.received_memories[2], {}
        )

        self.assertEqual(
            first["memory_entry_count"], 1
        )

    def test_18_memory_capacity(self):

        agent, provider, registry = self.create_agent([
            self.remember("large", "x" * 5000),
            self.remember("factory", self.FACTORY),
            self.FINISH
        ])

        report = agent.run("Test memory capacity.")

        self.assertEqual(
            report["rejected_decisions"], 1
        )

        self.assertEqual(
            report["memory_entry_count"], 1
        )

        self.assertNotIn(
            "large",
            report["working_memory"]["entries"]
        )

    def test_19_completion_preserved(self):

        agent, provider, registry = self.create_agent([
            self.remember("factory", self.FACTORY),
            self.FINISH
        ])

        report = agent.run("Test completion.")

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertFalse(
            report["completion"]["verified"]
        )

    def test_20_complete_exploration_workflow(self):

        agent, provider, registry = self.create_agent([
            self.move(811, 892),
            self.remember("factory", self.FACTORY),

            self.move(896, 892),
            self.remember("assembly", self.ASSEMBLY),

            self.list_memories(),
            self.FINISH
        ])

        report = agent.run("Investigate buildings.")

        self.assertEqual(
            report["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

        self.assertEqual(
            report["completed_steps"], 6
        )

        self.assertEqual(
            report["game_actions"], 2
        )

        self.assertEqual(
            report["memory_actions"], 3
        )

        self.assertEqual(
            report["memory_entry_count"], 2
        )

        self.assertEqual(
            report["rejected_decisions"], 0
        )

        self.assertEqual(
            report["total_tokens"], 600
        )

        self.assertEqual(
            set(provider.received_memories[5]),
            {"factory", "assembly"}
        )


if __name__ == "__main__":

    unittest.main()
