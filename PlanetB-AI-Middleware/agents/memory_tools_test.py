
import unittest
import json

from agents.working_memory import WorkingMemory
from agents.memory_tools import MemoryTools


class MemoryToolsTests(unittest.TestCase):

    def setUp(self):

        self.memory = WorkingMemory()
        self.tools = MemoryTools(self.memory)

        self.example = {
            "name": "Factory",
            "quantity": 6,
            "purpose": "Creates intermediate products."
        }

    def remember_example(self):

        return self.tools.execute(
            "remember",
            {
                "key": "building.factory",
                "value": json.dumps(self.example)
            }
        )

    # ======================================
    # TOOL DEFINITIONS
    # ======================================

    def test_01_tool_names(self):

        self.assertEqual(
            set(self.tools.get_tool_names()),
            {
                "remember",
                "recall",
                "list_memories",
                "forget"
            }
        )

    def test_02_memory_tool_detection(self):

        for name in self.tools.get_tool_names():

            self.assertTrue(
                self.tools.is_memory_tool(name)
            )

        self.assertFalse(
            self.tools.is_memory_tool("click")
        )

    def test_03_definitions_protected(self):

        definitions = self.tools.get_definitions()

        definitions[0]["name"] = "modified"

        self.assertIn(
            "remember",
            self.tools.get_tool_names()
        )

    def test_04_single_definition_protected(self):

        definition = self.tools.get_definition(
            "remember"
        )

        definition["parameters"]["required"].clear()

        original = self.tools.get_definition(
            "remember"
        )

        self.assertEqual(
            original["parameters"]["required"],
            ["key", "value"]
        )

    def test_05_unknown_definition(self):

        with self.assertRaises(ValueError):

            self.tools.get_definition("unknown")

    # ======================================
    # MEMORY OPERATIONS
    # ======================================

    def test_06_remember(self):

        result = self.remember_example()

        self.assertTrue(result["success"])

        self.assertEqual(
            result["entry"]["value"],
            self.example
        )

    def test_07_recall(self):

        self.remember_example()

        result = self.tools.execute(
            "recall",
            {"key": "building.factory"}
        )

        self.assertEqual(
            result["entry"]["value"],
            self.example
        )

    def test_08_update(self):

        self.remember_example()

        updated = {
            **self.example,
            "quantity": 8
        }

        result = self.tools.execute(
            "remember",
            {
                "key": "building.factory",
                "value": json.dumps(updated)
            }
        )

        self.assertTrue(result["updated"])

        self.assertEqual(
            self.memory.recall(
                "building.factory"
            )["value"],
            updated
        )

        self.assertEqual(
            self.memory.get_status()["entry_count"],
            1
        )

    def test_09_list_memories(self):

        self.remember_example()

        result = self.tools.execute(
            "list_memories"
        )

        self.assertEqual(
            result["status"]["entry_count"],
            1
        )

        self.assertIn(
            "building.factory",
            result["entries"]
        )

    def test_10_list_empty_memory(self):

        result = self.tools.execute(
            "list_memories"
        )

        self.assertEqual(result["entries"], {})

        self.assertEqual(
            result["status"]["entry_count"],
            0
        )

    def test_11_forget(self):

        self.remember_example()

        result = self.tools.execute(
            "forget",
            {"key": "building.factory"}
        )

        self.assertTrue(result["deleted"])

        self.assertFalse(
            self.memory.contains(
                "building.factory"
            )
        )

    # ======================================
    # ACTION CLASSIFICATION
    # ======================================

    def test_12_action_classification(self):

        results = [
            self.remember_example(),

            self.tools.execute(
                "recall",
                {"key": "building.factory"}
            ),

            self.tools.execute("list_memories"),

            self.tools.execute(
                "forget",
                {"key": "building.factory"}
            )
        ]

        for result in results:

            with self.subTest(tool=result["tool"]):

                self.assertTrue(result["success"])
                self.assertTrue(result["memory_action"])
                self.assertFalse(result["game_action"])

    # ======================================
    # ARGUMENT VALIDATION
    # ======================================

    def test_13_invalid_memory_instance(self):

        for value in [None, {}, "memory", 42]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    MemoryTools(value)

    def test_14_unknown_tool(self):

        with self.assertRaises(ValueError):

            self.tools.execute("unknown", {})

    def test_15_invalid_argument_type(self):

        for value in [[], "text", 42, True]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.tools.execute(
                        "remember", value
                    )

    def test_16_missing_arguments(self):

        cases = [
            ("remember", {}),
            ("remember", {"key": "test"}),
            ("remember", {"value": "42"}),
            ("recall", {}),
            ("forget", {})
        ]

        for name, arguments in cases:

            with self.subTest(tool=name):

                with self.assertRaises(ValueError):

                    self.tools.execute(
                        name, arguments
                    )

    def test_17_unexpected_arguments(self):

        cases = [
            (
                "remember",
                {
                    "key": "test",
                    "value": "42",
                    "extra": True
                }
            ),
            (
                "recall",
                {"key": "test", "extra": True}
            ),
            (
                "forget",
                {"key": "test", "extra": True}
            ),
            (
                "list_memories",
                {"extra": True}
            )
        ]

        for name, arguments in cases:

            with self.subTest(tool=name):

                with self.assertRaises(ValueError):

                    self.tools.execute(
                        name, arguments
                    )

    def test_18_invalid_keys(self):

        for key in ["", "   ", None, 42, "x" * 129]:

            with self.subTest(key=key):

                with self.assertRaises(ValueError):

                    self.tools.execute(
                        "remember",
                        {
                            "key": key,
                            "value": "42"
                        }
                    )

    def test_19_invalid_json(self):

        values = [
            "",
            "not JSON",
            "{invalid}",
            "[1,2,",
            "NaN",
            "Infinity",
            "-Infinity",
            '{"value": NaN}'
        ]

        for value in values:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.tools.execute(
                        "remember",
                        {
                            "key": "test",
                            "value": value
                        }
                    )

        self.assertEqual(
            self.memory.list_memories(), {}
        )

    def test_20_non_string_value(self):

        values = [
            42,
            True,
            None,
            {"quantity": 6},
            [1, 2, 3]
        ]

        for value in values:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.tools.execute(
                        "remember",
                        {
                            "key": "test",
                            "value": value
                        }
                    )

    def test_21_supported_json_values(self):

        values = [
            "text",
            42,
            3.14,
            True,
            False,
            None,
            [1, 2, 3],
            {"quantity": 6}
        ]

        for index, value in enumerate(values):

            with self.subTest(value=value):

                key = f"test.{index}"

                self.tools.execute(
                    "remember",
                    {
                        "key": key,
                        "value": json.dumps(value)
                    }
                )

                self.assertEqual(
                    self.memory.recall(key)["value"],
                    value
                )

    # ======================================
    # ERROR HANDLING
    # ======================================

    def test_22_missing_recall(self):

        with self.assertRaisesRegex(
            ValueError,
            "Memory entry not found"
        ):

            self.tools.execute(
                "recall",
                {"key": "missing"}
            )

    def test_23_missing_forget(self):

        with self.assertRaisesRegex(
            ValueError,
            "Memory entry not found"
        ):

            self.tools.execute(
                "forget",
                {"key": "missing"}
            )

    def test_24_memory_limit_preserved(self):

        memory = WorkingMemory(max_entries=1)

        tools = MemoryTools(memory)

        tools.execute(
            "remember",
            {
                "key": "first",
                "value": "42"
            }
        )

        with self.assertRaises(ValueError):

            tools.execute(
                "remember",
                {
                    "key": "second",
                    "value": "43"
                }
            )

        self.assertEqual(
            memory.get_status()["entry_count"],
            1
        )

        self.assertEqual(
            memory.recall("first")["value"],
            42
        )

    def test_25_failed_update_preserves_memory(self):

        self.remember_example()

        previous = self.memory.list_memories()

        with self.assertRaises(ValueError):

            self.tools.execute(
                "remember",
                {
                    "key": "building.factory",
                    "value": "{invalid JSON}"
                }
            )

        self.assertEqual(
            self.memory.list_memories(),
            previous
        )

    # ======================================
    # DATA INTEGRITY
    # ======================================

    def test_26_arguments_unchanged(self):

        arguments = {
            "key": "test",
            "value": '{"quantity":6}'
        }

        original = arguments.copy()

        self.tools.execute(
            "remember", arguments
        )

        self.assertEqual(arguments, original)

    def test_27_recall_result_protected(self):

        self.remember_example()

        result = self.tools.execute(
            "recall",
            {"key": "building.factory"}
        )

        result["entry"]["value"]["quantity"] = 999

        self.assertEqual(
            self.memory.recall(
                "building.factory"
            )["value"]["quantity"],
            6
        )

    def test_28_list_result_protected(self):

        self.remember_example()

        result = self.tools.execute(
            "list_memories"
        )

        result["entries"]["building.factory"][
            "value"
        ]["quantity"] = 999

        self.assertEqual(
            self.memory.recall(
                "building.factory"
            )["value"]["quantity"],
            6
        )

    def test_29_validation_without_execution(self):

        self.assertTrue(
            self.tools.validate(
                "remember",
                {
                    "key": "test",
                    "value": "42"
                }
            )
        )

        self.assertEqual(
            self.memory.list_memories(), {}
        )

    def test_30_result_json_serializable(self):

        results = [
            self.remember_example(),

            self.tools.execute(
                "recall",
                {"key": "building.factory"}
            ),

            self.tools.execute("list_memories"),

            self.tools.execute(
                "forget",
                {"key": "building.factory"}
            )
        ]

        for result in results:

            json.dumps(
                result,
                allow_nan=False
            )


if __name__ == "__main__":

    unittest.main()
