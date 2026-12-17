import unittest

from agents.task_completion import TaskCompletion


class TaskCompletionTests(unittest.TestCase):

    def setUp(self):

        self.arguments = {
            "summary": "All three UI elements inspected.",
            "evidence": "Three successful hover actions."
        }

    def test_tool_name(self):

        definition = TaskCompletion.get_definition()

        self.assertEqual(
            definition["name"],
            "finish_task"
        )

    def test_valid_arguments(self):

        self.assertTrue(
            TaskCompletion.validate(self.arguments)
        )

    def test_execution(self):

        result = TaskCompletion.execute(self.arguments)

        self.assertTrue(result["success"])

    def test_termination(self):

        result = TaskCompletion.execute(self.arguments)

        self.assertTrue(result["terminate"])

    def test_completion_status(self):

        result = TaskCompletion.execute(self.arguments)

        self.assertEqual(
            result["status"],
            "OBJECTIVE_REPORTED_COMPLETE"
        )

    def test_not_automatically_verified(self):

        result = TaskCompletion.execute(self.arguments)

        self.assertFalse(result["verified"])

    def test_missing_summary(self):

        del self.arguments["summary"]

        with self.assertRaises(ValueError):

            TaskCompletion.execute(self.arguments)

    def test_missing_evidence(self):

        del self.arguments["evidence"]

        with self.assertRaises(ValueError):

            TaskCompletion.execute(self.arguments)

    def test_empty_summary(self):

        self.arguments["summary"] = ""

        with self.assertRaises(ValueError):

            TaskCompletion.execute(self.arguments)

    def test_empty_evidence(self):

        self.arguments["evidence"] = "   "

        with self.assertRaises(ValueError):

            TaskCompletion.execute(self.arguments)

    def test_invalid_type(self):

        self.arguments["summary"] = 123

        with self.assertRaises(ValueError):

            TaskCompletion.execute(self.arguments)

    def test_invalid_arguments(self):

        with self.assertRaises(ValueError):

            TaskCompletion.execute(None)

    def test_unexpected_argument(self):

        self.arguments["extra"] = True

        with self.assertRaises(ValueError):

            TaskCompletion.execute(self.arguments)

    def test_definition_copy(self):

        definition = TaskCompletion.get_definition()

        definition["name"] = "modified"

        self.assertEqual(
            TaskCompletion.get_definition()["name"],
            "finish_task"
        )

    def test_original_arguments_unchanged(self):

        original = self.arguments.copy()

        TaskCompletion.execute(self.arguments)

        self.assertEqual(
            self.arguments,
            original
        )


if __name__ == "__main__":

    unittest.main()