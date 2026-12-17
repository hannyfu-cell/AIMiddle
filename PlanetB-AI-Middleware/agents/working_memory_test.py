
import unittest
import json

from datetime import datetime

from agents.working_memory import WorkingMemory


class WorkingMemoryTests(unittest.TestCase):

    def setUp(self):

        self.memory = WorkingMemory()

        self.example = {
            "name": "Example",
            "quantity": 6,
            "purpose": "Test information"
        }

    # ======================================
    # BASIC MEMORY OPERATIONS
    # ======================================

    def test_01_initial_memory_empty(self):

        self.assertEqual(
            self.memory.list_memories(), {}
        )

        self.assertEqual(
            self.memory.get_status()["entry_count"], 0
        )

    def test_02_remember(self):

        result = self.memory.remember(
            "test.object", self.example
        )

        self.assertTrue(result["success"])
        self.assertFalse(result["updated"])

        self.assertEqual(
            result["entry"]["value"],
            self.example
        )

    def test_03_recall(self):

        self.memory.remember(
            "test.object", self.example
        )

        entry = self.memory.recall("test.object")

        self.assertEqual(
            entry["value"], self.example
        )

    def test_04_update(self):

        self.memory.remember("quantity", 6)

        result = self.memory.remember(
            "quantity", 8
        )

        self.assertTrue(result["updated"])

        self.assertEqual(
            self.memory.recall("quantity")["value"], 8
        )

        self.assertEqual(
            self.memory.get_status()["entry_count"], 1
        )

    def test_05_contains(self):

        self.assertFalse(
            self.memory.contains("test.object")
        )

        self.memory.remember(
            "test.object", self.example
        )

        self.assertTrue(
            self.memory.contains("test.object")
        )

    def test_06_forget(self):

        self.memory.remember(
            "test.object", self.example
        )

        result = self.memory.forget("test.object")

        self.assertTrue(result["success"])
        self.assertTrue(result["deleted"])

        self.assertFalse(
            self.memory.contains("test.object")
        )

    def test_07_clear(self):

        self.memory.remember("first", 1)
        self.memory.remember("second", 2)

        result = self.memory.clear()

        self.assertEqual(
            result["removed_entries"], 2
        )

        self.assertEqual(
            self.memory.list_memories(), {}
        )

    def test_08_missing_recall(self):

        with self.assertRaises(KeyError):

            self.memory.recall("missing")

    def test_09_missing_forget(self):

        with self.assertRaises(KeyError):

            self.memory.forget("missing")

    # ======================================
    # DATA VALIDATION
    # ======================================

    def test_10_supported_json_types(self):

        values = [
            "text",
            42,
            3.14,
            True,
            False,
            None,
            [1, 2, 3],
            {"nested": {"quantity": 6}}
        ]

        for index, value in enumerate(values):

            with self.subTest(value=value):

                key = f"value.{index}"

                self.memory.remember(key, value)

                self.assertEqual(
                    self.memory.recall(key)["value"],
                    value
                )

    def test_11_invalid_keys(self):

        invalid_keys = [
            "",
            "   ",
            None,
            123,
            True,
            "x" * 129
        ]

        for key in invalid_keys:

            with self.subTest(key=key):

                with self.assertRaises(ValueError):

                    self.memory.remember(key, 1)

    def test_12_key_normalization(self):

        self.memory.remember(
            "  test.object  ", 42
        )

        self.assertTrue(
            self.memory.contains("test.object")
        )

        self.assertEqual(
            self.memory.recall("test.object")["value"],
            42
        )

    def test_13_invalid_values(self):

        invalid_values = [
            object(),
            {1, 2, 3},
            b"binary data",
            float("nan"),
            float("inf"),
            float("-inf")
        ]

        for value in invalid_values:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.memory.remember(
                        "invalid", value
                    )

        self.assertEqual(
            self.memory.list_memories(), {}
        )

    def test_14_circular_reference(self):

        value = []

        value.append(value)

        with self.assertRaises(ValueError):

            self.memory.remember(
                "circular", value
            )

    # ======================================
    # COPY PROTECTION
    # ======================================

    def test_15_original_value_protected(self):

        value = {"items": [1, 2, 3]}

        self.memory.remember("test", value)

        value["items"].append(4)

        self.assertEqual(
            self.memory.recall("test")["value"],
            {"items": [1, 2, 3]}
        )

    def test_16_recalled_value_protected(self):

        self.memory.remember(
            "test", {"quantity": 6}
        )

        entry = self.memory.recall("test")

        entry["value"]["quantity"] = 999

        self.assertEqual(
            self.memory.recall("test")["value"]["quantity"],
            6
        )

    def test_17_list_memories_protected(self):

        self.memory.remember("test", 42)

        entries = self.memory.list_memories()

        entries["test"]["value"] = 999

        self.assertEqual(
            self.memory.recall("test")["value"],
            42
        )

    def test_18_remember_result_protected(self):

        result = self.memory.remember(
            "test", {"quantity": 6}
        )

        result["entry"]["value"]["quantity"] = 999

        self.assertEqual(
            self.memory.recall("test")["value"]["quantity"],
            6
        )

    # ======================================
    # MEMORY LIMITS
    # ======================================

    def test_19_entry_limit(self):

        memory = WorkingMemory(max_entries=2)

        memory.remember("first", 1)
        memory.remember("second", 2)

        with self.assertRaises(ValueError):

            memory.remember("third", 3)

        self.assertEqual(
            memory.get_status()["entry_count"], 2
        )

    def test_20_update_at_entry_limit(self):

        memory = WorkingMemory(max_entries=1)

        memory.remember("test", 1)
        memory.remember("test", 2)

        self.assertEqual(
            memory.recall("test")["value"], 2
        )

    def test_21_value_size_limit(self):

        memory = WorkingMemory(
            max_value_bytes=20
        )

        with self.assertRaises(ValueError):

            memory.remember(
                "large", "x" * 100
            )

        self.assertEqual(
            memory.get_status()["entry_count"], 0
        )

    def test_22_total_size_limit(self):

        memory = WorkingMemory(
            max_total_bytes=300
        )

        memory.remember("first", "x" * 100)

        previous = memory.list_memories()

        with self.assertRaises(ValueError):

            memory.remember(
                "second", "x" * 100
            )

        self.assertEqual(
            memory.list_memories(), previous
        )

    def test_23_failed_update_preserves_value(self):

        memory = WorkingMemory(
            max_value_bytes=20
        )

        memory.remember("test", "original")

        previous = memory.recall("test")

        with self.assertRaises(ValueError):

            memory.remember(
                "test", "x" * 100
            )

        self.assertEqual(
            memory.recall("test"), previous
        )

    def test_24_forget_releases_capacity(self):

        memory = WorkingMemory(max_entries=1)

        memory.remember("first", 1)
        memory.forget("first")
        memory.remember("second", 2)

        self.assertEqual(
            memory.recall("second")["value"], 2
        )

    def test_25_invalid_limits(self):

        names = [
            "max_entries",
            "max_value_bytes",
            "max_total_bytes"
        ]

        for name in names:

            for value in [0, -1, True, 1.5, "100"]:

                with self.subTest(
                    name=name, value=value
                ):

                    with self.assertRaises(ValueError):

                        WorkingMemory(
                            **{name: value}
                        )

    # ======================================
    # TIMESTAMPS AND EXPORT
    # ======================================

    def test_26_timestamps(self):

        self.memory.remember("test", 1)

        original = self.memory.recall("test")

        self.memory.remember("test", 2)

        updated = self.memory.recall("test")

        self.assertEqual(
            original["created_at"],
            updated["created_at"]
        )

        self.assertGreaterEqual(
            datetime.fromisoformat(updated["updated_at"]),
            datetime.fromisoformat(original["updated_at"])
        )

        self.assertIsNotNone(
            datetime.fromisoformat(
                updated["created_at"]
            ).tzinfo
        )

    def test_27_export(self):

        self.memory.remember(
            "test.object", self.example
        )

        exported = self.memory.export()

        self.assertEqual(
            exported["schema_version"], 1
        )

        self.assertEqual(
            exported["data_type"], "WORKING_MEMORY"
        )

        self.assertEqual(
            exported["status"]["entry_count"], 1
        )

        self.assertEqual(
            exported["entries"]["test.object"]["value"],
            self.example
        )

        # Export must be JSON serializable.
        json.dumps(exported, allow_nan=False)

    def test_28_export_protected(self):

        self.memory.remember("test", 42)

        exported = self.memory.export()

        exported["entries"]["test"]["value"] = 999

        self.assertEqual(
            self.memory.recall("test")["value"],
            42
        )

    def test_29_memory_size_tracking(self):

        initial_size = (
            self.memory.get_status()["used_bytes"]
        )

        self.memory.remember("test", "example")

        self.assertGreater(
            self.memory.get_status()["used_bytes"],
            initial_size
        )

        self.memory.forget("test")

        self.assertEqual(
            self.memory.get_status()["used_bytes"],
            initial_size
        )

    def test_30_unicode_byte_count(self):

        self.assertEqual(
            WorkingMemory.size_bytes("ä"), 4
        )


if __name__ == "__main__":

    unittest.main()
