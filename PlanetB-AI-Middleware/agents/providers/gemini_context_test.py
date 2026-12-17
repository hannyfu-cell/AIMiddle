
import unittest
import json

from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

from PIL import Image
from google.genai import types

from agents.providers.gemini_provider import GeminiProvider
from agents.providers.base_provider import BaseProvider
from agents.tool_definitions import ToolDefinitions
from agents.memory_tools import MemoryTools


class GeminiContextTests(unittest.TestCase):

    def setUp(self):

        # Create provider without connecting to Gemini.
        self.provider = GeminiProvider.__new__(
            GeminiProvider
        )

        BaseProvider.__init__(
            self.provider,
            "test-model"
        )

        self.provider.client = Mock()

        self.provider.last_usage = None
        self.provider.last_raw_decision = None

        self.image = Image.new(
            "RGB",
            (1936, 1048),
            color="black"
        )

        self.tools = [
            ToolDefinitions.get_definition("move_mouse")
        ]

        self.tools.extend(
            MemoryTools.get_definitions()
        )

        self.memory = {
            "building.factory": {
                "key": "building.factory",
                "value": {
                    "name": "Factory",
                    "quantity": 6,
                    "purpose": "Creates intermediate products."
                }
            },
            "building.assembly_plant": {
                "key": "building.assembly_plant",
                "value": {
                    "name": "Assembly Plant",
                    "quantity": 4,
                    "purpose": "Creates finished products."
                }
            }
        }

        self.history = [
            {
                "step": step,
                "decision": {
                    "name": "move_mouse",
                    "arguments": {
                        "x": 500,
                        "y": 400
                    }
                },
                "raw_decision": {
                    "name": "move_mouse",
                    "arguments": {
                        "x": 258,
                        "y": 382
                    }
                },
                "status": "EXECUTED",
                "executed": True,
                "result": {
                    "success": True
                },
                "usage": {
                    "total_tokens": 100
                }
            }
            for step in range(1, 16)
        ]

        self.set_response(
            "move_mouse",
            {"x": 500, "y": 500}
        )

    # ======================================
    # MOCK RESPONSE
    # ======================================

    def set_response(self, name, arguments):

        response = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    finish_reason=types.FinishReason.STOP
                )
            ],
            usage_metadata=SimpleNamespace(
                prompt_token_count=80,
                candidates_token_count=20,
                thoughts_token_count=0,
                total_token_count=100
            ),
            function_calls=[
                SimpleNamespace(
                    name=name,
                    args=arguments
                )
            ]
        )

        self.provider.client.models.generate_content.return_value = (
            response
        )

    # ======================================
    # CAPTURE PROMPT
    # ======================================

    def capture_prompt(self, history=None, memory=None):

        self.provider.decide_action(
            image=self.image,
            objective="Investigate available buildings.",
            tools=self.tools,
            history=history,
            memory=memory
        )

        arguments = (
            self.provider.client.models
            .generate_content.call_args.kwargs
        )

        return arguments["contents"][0]

    @staticmethod
    def extract_history(prompt):

        marker = (
            "Previous actions "
            "(coordinates in pixels):\n"
        )

        content = prompt.split(marker, 1)[1]

        history, _ = json.JSONDecoder().raw_decode(
            content
        )

        return history

    @staticmethod
    def extract_memory(prompt):

        marker = (
            "Current working memory "
            "(agent-reported, not verified):\n"
        )

        content = prompt.split(marker, 1)[1]

        memory, _ = json.JSONDecoder().raw_decode(
            content
        )

        return memory

    # ======================================
    # MEMORY CONTEXT
    # ======================================

    def test_01_memory_in_prompt(self):

        prompt = self.capture_prompt(
            memory=self.memory
        )

        self.assertEqual(
            self.extract_memory(prompt),
            self.memory
        )

    def test_02_empty_memory(self):

        prompt = self.capture_prompt(memory={})

        self.assertEqual(
            self.extract_memory(prompt),
            {}
        )

    def test_03_memory_disabled(self):

        prompt = self.capture_prompt(memory=None)

        self.assertNotIn(
            "Current working memory",
            prompt
        )

    def test_04_memory_not_verified(self):

        prompt = self.capture_prompt(
            memory=self.memory
        )

        self.assertIn(
            "agent-reported, not verified",
            prompt
        )

    def test_05_memory_instructions(self):

        prompt = self.capture_prompt(
            memory=self.memory
        )

        self.assertIn(
            "Store useful new observations with remember",
            prompt
        )

        self.assertIn(
            "Use stored findings",
            prompt
        )

    # ======================================
    # HISTORY OPTIMIZATION
    # ======================================

    def test_06_history_limited(self):

        prompt = self.capture_prompt(
            history=self.history,
            memory=self.memory
        )

        history = self.extract_history(prompt)

        self.assertEqual(len(history), 10)

        self.assertEqual(
            [entry["step"] for entry in history],
            list(range(6, 16))
        )

    def test_07_full_history_without_memory(self):

        prompt = self.capture_prompt(
            history=self.history,
            memory=None
        )

        self.assertEqual(
            self.extract_history(prompt),
            self.history
        )

    def test_08_usage_removed(self):

        prompt = self.capture_prompt(
            history=self.history,
            memory=self.memory
        )

        for entry in self.extract_history(prompt):

            self.assertNotIn("usage", entry)

    def test_09_raw_decision_removed(self):

        prompt = self.capture_prompt(
            history=self.history,
            memory=self.memory
        )

        for entry in self.extract_history(prompt):

            self.assertNotIn(
                "raw_decision", entry
            )

    def test_10_rejection_feedback_preserved(self):

        history = [
            {
                "step": 1,
                "decision": {
                    "name": "move_mouse",
                    "arguments": {
                        "x": 500,
                        "y": 400
                    }
                },
                "status": "REJECTED",
                "executed": False,
                "error": "Loop detected"
            }
        ]

        prompt = self.capture_prompt(
            history=history,
            memory=self.memory
        )

        entry = self.extract_history(prompt)[0]

        self.assertEqual(
            entry["status"], "REJECTED"
        )

        self.assertEqual(
            entry["error"], "Loop detected"
        )

    def test_11_duplicate_memory_value_removed(self):

        history = [
            {
                "step": 1,
                "decision": {
                    "name": "remember",
                    "arguments": {
                        "key": "building.factory",
                        "value": json.dumps(
                            self.memory[
                                "building.factory"
                            ]["value"]
                        )
                    }
                },
                "status": "MEMORY_EXECUTED"
            }
        ]

        prompt = self.capture_prompt(
            history=history,
            memory=self.memory
        )

        entry = self.extract_history(prompt)[0]

        self.assertNotIn(
            "value",
            entry["decision"]["arguments"]
        )

        self.assertEqual(
            self.extract_memory(prompt),
            self.memory
        )

    # ======================================
    # DATA INTEGRITY
    # ======================================

    def test_12_original_history_unchanged(self):

        original = deepcopy(self.history)

        self.capture_prompt(
            history=self.history,
            memory=self.memory
        )

        self.assertEqual(
            self.history, original
        )

    def test_13_original_memory_unchanged(self):

        original = deepcopy(self.memory)

        self.capture_prompt(
            history=self.history,
            memory=self.memory
        )

        self.assertEqual(
            self.memory, original
        )

    def test_14_original_tools_unchanged(self):

        original = deepcopy(self.tools)

        self.capture_prompt(
            memory=self.memory
        )

        self.assertEqual(
            self.tools, original
        )

    # ======================================
    # TOOL COMPATIBILITY
    # ======================================

    def test_15_memory_tool_definitions(self):

        converted = self.provider.convert_tools(
            self.tools
        )

        names = {
            declaration.name
            for declaration in
            converted[0].function_declarations
        }

        self.assertTrue({
            "remember",
            "recall",
            "list_memories",
            "forget"
        }.issubset(names))

    def test_16_memory_arguments_unchanged(self):

        arguments = {
            "key": "building.factory",
            "value": '{"quantity":6}'
        }

        self.set_response(
            "remember",
            arguments
        )

        decision = self.provider.decide_action(
            image=self.image,
            objective="Test memory action.",
            tools=self.tools,
            memory={}
        )

        self.assertEqual(
            decision,
            {
                "name": "remember",
                "arguments": arguments
            }
        )

    def test_17_coordinate_conversion_preserved(self):

        decision = self.provider.decide_action(
            image=self.image,
            objective="Test coordinates.",
            tools=self.tools,
            memory=self.memory
        )

        self.assertEqual(
            decision["name"],
            "move_mouse"
        )

        self.assertEqual(
            decision["arguments"],
            {"x": 968, "y": 524}
        )

    def test_18_token_tracking_preserved(self):

        self.capture_prompt(
            memory=self.memory
        )

        self.assertEqual(
            self.provider.last_usage["total_tokens"],
            100
        )

    def test_19_single_api_call(self):

        self.capture_prompt(
            history=self.history,
            memory=self.memory
        )

        self.provider.client.models.generate_content.assert_called_once()

    def test_20_prompt_size_reduction(self):

        original_prompt = self.capture_prompt(
            history=self.history,
            memory=None
        )

        optimized_prompt = self.capture_prompt(
            history=self.history,
            memory=self.memory
        )

        self.assertLess(
            len(optimized_prompt.encode("utf-8")),
            len(original_prompt.encode("utf-8"))
        )


if __name__ == "__main__":

    unittest.main()
