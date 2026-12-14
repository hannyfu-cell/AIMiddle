import unittest

from copy import deepcopy
from unittest.mock import Mock, call

from game.directional_boundary import DirectionalBoundary


class DirectionalEndpointTest(unittest.TestCase):

    def setUp(self):

        self.boundary = DirectionalBoundary()

        self.original_tile = (34.3, 187.7)
        self.neighbor_tile = (34.3, 187.5)
        self.other_tile = (34.4, 187.6)

        self.start = (954, 505)
        self.end = (944, 505)

        self.window_size = (1938, 1038)

        self.line = self.boundary.create_line(
            start=self.start,
            end=self.end,
            window_size=self.window_size
        )

        self.reader = Mock(
            side_effect=self.simulated_tile_reader
        )

    def simulated_tile_reader(self, x, y):

        if x >= 950:

            return self.original_tile

        return self.neighbor_tile

    def validate(self, **overrides):

        arguments = {
            "line": self.line,
            "original_tile": self.original_tile,
            "neighbor_tile": self.neighbor_tile,
            "get_tile_id": self.reader,
            "rounds": 3
        }

        arguments.update(overrides)

        return self.boundary.validate_endpoints(
            **arguments
        )

    # ==========================================
    # SUCCESSFUL VALIDATION
    # ==========================================

    def test_valid_endpoints(self):

        result = self.validate()

        self.assertTrue(
            result["endpoints_validated"]
        )

        self.assertEqual(
            result["validation_rounds"],
            3
        )

        self.assertEqual(
            result["validation_samples"],
            6
        )

    def test_single_validation_round(self):

        result = self.validate(rounds=1)

        self.assertEqual(
            result["validation_samples"],
            2
        )

        self.assertEqual(
            self.reader.call_count,
            2
        )

    def test_five_validation_rounds(self):

        result = self.validate(rounds=5)

        self.assertEqual(
            result["validation_samples"],
            10
        )

        self.assertEqual(
            self.reader.call_count,
            10
        )

    def test_correct_reading_order(self):

        self.validate()

        expected_calls = [
            call(*self.start),
            call(*self.end)
        ] * 3

        self.assertEqual(
            self.reader.call_args_list,
            expected_calls
        )

    def test_result_metadata(self):

        result = self.validate()

        self.assertEqual(
            result["start"],
            self.start
        )

        self.assertEqual(
            result["end"],
            self.end
        )

        self.assertEqual(
            result["original_tile"],
            self.original_tile
        )

        self.assertEqual(
            result["neighbor_tile"],
            self.neighbor_tile
        )

    # ==========================================
    # INCORRECT TILE IDENTIFICATION
    # ==========================================

    def test_start_inside_neighbor(self):

        self.reader.side_effect = [
            self.neighbor_tile
        ]

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            1
        )

    def test_start_inside_other_tile(self):

        self.reader.side_effect = [
            self.other_tile
        ]

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            1
        )

    def test_end_inside_original(self):

        self.reader.side_effect = [
            self.original_tile,
            self.original_tile
        ]

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            2
        )

    def test_end_inside_other_tile(self):

        self.reader.side_effect = [
            self.original_tile,
            self.other_tile
        ]

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            2
        )

    def test_unknown_start_tile(self):

        self.reader.side_effect = [None]

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            1
        )

    def test_unknown_end_tile(self):

        self.reader.side_effect = [
            self.original_tile,
            None
        ]

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            2
        )

    # ==========================================
    # UNSTABLE COORDINATE RECOGNITION
    # ==========================================

    def test_start_changes_in_second_round(self):

        self.reader.side_effect = [
            self.original_tile,
            self.neighbor_tile,
            self.other_tile
        ]

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            3
        )

    def test_end_changes_in_third_round(self):

        self.reader.side_effect = [
            self.original_tile,
            self.neighbor_tile,

            self.original_tile,
            self.neighbor_tile,

            self.original_tile,
            self.other_tile
        ]

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            6
        )

    def test_coordinate_recognition_error(self):

        self.reader.side_effect = ValueError(
            "Invalid coordinates!"
        )

        with self.assertRaises(ValueError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            1
        )

    def test_capture_error(self):

        self.reader.side_effect = RuntimeError(
            "Screenshot capture failed!"
        )

        with self.assertRaises(RuntimeError):

            self.validate()

        self.assertEqual(
            self.reader.call_count,
            1
        )

    # ==========================================
    # INVALID PARAMETERS
    # ==========================================

    def test_invalid_validation_rounds(self):

        for rounds in [
            0,
            -1,
            1.5,
            True,
            None
        ]:

            with self.subTest(rounds=rounds):

                with self.assertRaises(ValueError):

                    self.validate(rounds=rounds)

        self.reader.assert_not_called()

    def test_invalid_tile_reader(self):

        with self.assertRaises(ValueError):

            self.validate(get_tile_id=None)

        self.reader.assert_not_called()

    def test_identical_tile_ids(self):

        with self.assertRaises(ValueError):

            self.validate(
                neighbor_tile=self.original_tile
            )

        self.reader.assert_not_called()

    # ==========================================
    # INVALID RASTER LINES
    # ==========================================

    def test_unvalidated_line(self):

        line = deepcopy(self.line)

        line["validated"] = False

        with self.assertRaises(ValueError):

            self.validate(line=line)

        self.reader.assert_not_called()

    def test_empty_line_points(self):

        line = deepcopy(self.line)

        line["points"] = []

        with self.assertRaises(ValueError):

            self.validate(line=line)

        self.reader.assert_not_called()

    def test_incorrect_start_position(self):

        line = deepcopy(self.line)

        line["start"] = (955, 505)

        with self.assertRaises(ValueError):

            self.validate(line=line)

        self.reader.assert_not_called()

    def test_incorrect_end_position(self):

        line = deepcopy(self.line)

        line["end"] = (943, 505)

        with self.assertRaises(ValueError):

            self.validate(line=line)

        self.reader.assert_not_called()

    def test_identical_start_and_end(self):

        line = deepcopy(self.line)

        line["end"] = line["start"]

        with self.assertRaises(ValueError):

            self.validate(line=line)

        self.reader.assert_not_called()

    def test_line_outside_window(self):

        line = deepcopy(self.line)

        line["window_size"] = (950, 1038)

        with self.assertRaises(ValueError):

            self.validate(line=line)

        self.reader.assert_not_called()

    def test_duplicate_raster_point(self):

        line = deepcopy(self.line)

        line["points"].insert(
            1,
            line["points"][0]
        )

        with self.assertRaises(ValueError):

            self.validate(line=line)

        self.reader.assert_not_called()

    def test_non_adjacent_raster_points(self):

        line = deepcopy(self.line)

        del line["points"][1]

        with self.assertRaises(ValueError):

            self.validate(line=line)

        self.reader.assert_not_called()

    # ==========================================
    # SAFETY AND DATA INTEGRITY
    # ==========================================

    def test_safety_flags(self):

        result = self.validate()

        self.assertTrue(
            result["endpoints_validated"]
        )

        self.assertFalse(
            result["camera_verified"]
        )

        self.assertTrue(
            result["requires_live_validation"]
        )

        self.assertFalse(
            result["valid_for_live_control"]
        )

    def test_input_line_unchanged(self):

        before = deepcopy(self.line)

        self.validate()

        self.assertEqual(
            before,
            self.line
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
