import unittest

from agents.providers.gemini_provider import GeminiProvider
from agents.tool_definitions import ToolDefinitions


class GeminiCoordinateTests(unittest.TestCase):

    def test_top_left(self):

        self.assertEqual(
            GeminiProvider.normalized_to_pixel(
                0, 0, 1936, 1048
            ),
            (0, 0)
        )

    def test_bottom_right(self):

        self.assertEqual(
            GeminiProvider.normalized_to_pixel(
                1000, 1000, 1936, 1048
            ),
            (1935, 1047)
        )

    def test_center(self):

        self.assertEqual(
            GeminiProvider.normalized_to_pixel(
                500, 500, 1936, 1048
            ),
            (968, 524)
        )

    def test_research_target(self):

        self.assertEqual(
            GeminiProvider.normalized_to_pixel(
                520, 82, 1936, 1048
            ),
            (1006, 86)
        )

    def test_factory_target(self):

        self.assertEqual(
            GeminiProvider.normalized_to_pixel(
                419, 932, 1936, 1048
            ),
            (811, 976)
        )

    def test_different_resolution(self):

        self.assertEqual(
            GeminiProvider.normalized_to_pixel(
                1000, 1000, 1280, 720
            ),
            (1279, 719)
        )

    def test_negative_coordinate(self):

        with self.assertRaises(ValueError):

            GeminiProvider.normalized_to_pixel(
                -1, 500, 1936, 1048
            )

    def test_coordinate_too_large(self):

        with self.assertRaises(ValueError):

            GeminiProvider.normalized_to_pixel(
                1001, 500, 1936, 1048
            )

    def test_float_coordinate(self):

        with self.assertRaises(ValueError):

            GeminiProvider.normalized_to_pixel(
                500.5, 500, 1936, 1048
            )

    def test_boolean_coordinate(self):

        with self.assertRaises(ValueError):

            GeminiProvider.normalized_to_pixel(
                True, 500, 1936, 1048
            )

    def test_invalid_resolution(self):

        with self.assertRaises(ValueError):

            GeminiProvider.normalized_to_pixel(
                500, 500, 0, 1048
            )

    def test_move_mouse_conversion(self):

        result = GeminiProvider.convert_action_arguments(
            "move_mouse",
            {"x": 520, "y": 82},
            1936,
            1048
        )

        self.assertEqual(
            result,
            {"x": 1006, "y": 86}
        )

    def test_click_conversion(self):

        result = GeminiProvider.convert_action_arguments(
            "click",
            {
                "x": 419,
                "y": 932,
                "button": "left"
            },
            1936,
            1048
        )

        self.assertEqual(
            result,
            {
                "x": 811,
                "y": 976,
                "button": "left"
            }
        )

    def test_wait_unchanged(self):

        result = GeminiProvider.convert_action_arguments(
            "wait",
            {"seconds": 2},
            1936,
            1048
        )

        self.assertEqual(
            result,
            {"seconds": 2}
        )

    def test_press_key_unchanged(self):

        result = GeminiProvider.convert_action_arguments(
            "press_key",
            {"key": "w"},
            1936,
            1048
        )

        self.assertEqual(
            result,
            {"key": "w"}
        )

    def test_missing_coordinates(self):

        with self.assertRaises(ValueError):

            GeminiProvider.convert_action_arguments(
                "move_mouse",
                {"x": 500},
                1936,
                1048
            )

    def test_original_arguments_unchanged(self):

        original = {
            "x": 520,
            "y": 82
        }

        GeminiProvider.convert_action_arguments(
            "move_mouse",
            original,
            1936,
            1048
        )

        self.assertEqual(
            original,
            {"x": 520, "y": 82}
        )

    def test_tool_schema_conversion(self):

        tools = [
            ToolDefinitions.get_definition("move_mouse")
        ]

        prepared = GeminiProvider.prepare_tools(tools)

        properties = (
            prepared[0]["parameters"]["properties"]
        )

        self.assertEqual(
            properties["x"]["maximum"],
            1000
        )

        self.assertEqual(
            properties["y"]["maximum"],
            1000
        )

    def test_original_tool_schema_unchanged(self):

        tools = [
            ToolDefinitions.get_definition("move_mouse")
        ]

        GeminiProvider.prepare_tools(tools)

        properties = (
            tools[0]["parameters"]["properties"]
        )

        self.assertNotIn(
            "maximum",
            properties["x"]
        )

    def test_non_coordinate_tool_unchanged(self):

        tools = [
            ToolDefinitions.get_definition("wait")
        ]

        prepared = GeminiProvider.prepare_tools(tools)

        self.assertEqual(
            tools,
            prepared
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)