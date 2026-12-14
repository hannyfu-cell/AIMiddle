import unittest

from unittest.mock import Mock, patch

from game.tile_boundary import TileBoundary


class BoundaryValidationTest(unittest.TestCase):

    def setUp(self):

        with patch("game.tile_boundary.TileInfo"):

            self.boundary = TileBoundary()

        self.original_id = (74.6, 115.8)
        self.neighbor_id = (74.7, 116.1)

        self.boundary.get_window_size = Mock(
            return_value=(1938, 1038)
        )

        self.boundary.get_tile_id = Mock()

        self.result = {
            "inside": (1062, 519),
            "outside": (1063, 519),
            "original_tile": self.original_id,
            "neighbor_tile": self.neighbor_id,
            "precision": 1
        }

    def test_valid_boundary(self):

        self.boundary.get_tile_id.side_effect = [
            self.original_id,
            self.neighbor_id
        ] * 3

        samples = self.boundary.validate_boundary(
            self.result,
            rounds=3
        )

        self.assertEqual(samples, 6)

        self.assertEqual(
            self.boundary.get_tile_id.call_count,
            6
        )

    def test_invalid_inside(self):

        self.boundary.get_tile_id.return_value = (
            self.neighbor_id
        )

        with self.assertRaises(RuntimeError):

            self.boundary.validate_boundary(
                self.result
            )

    def test_invalid_outside(self):

        self.boundary.get_tile_id.side_effect = [
            self.original_id,
            self.original_id
        ]

        with self.assertRaises(RuntimeError):

            self.boundary.validate_boundary(
                self.result
            )

    def test_late_coordinate_mismatch(self):

        self.boundary.get_tile_id.side_effect = [
            self.original_id,
            self.neighbor_id,
            self.original_id,
            self.neighbor_id,
            self.original_id,
            (75.0, 120.0)
        ]

        with self.assertRaises(RuntimeError):

            self.boundary.validate_boundary(
                self.result,
                rounds=3
            )

        self.assertEqual(
            self.boundary.get_tile_id.call_count,
            6
        )

    def test_recognition_failure(self):

        self.boundary.get_tile_id.side_effect = (
            ValueError("Invalid coordinates!")
        )

        with self.assertRaises(ValueError):

            self.boundary.validate_boundary(
                self.result
            )

    def test_capture_failure(self):

        self.boundary.get_tile_id.side_effect = (
            RuntimeError("Screenshot failed!")
        )

        with self.assertRaises(RuntimeError):

            self.boundary.validate_boundary(
                self.result
            )

    def test_invalid_rounds(self):

        for rounds in [0, -1, 1.5, True]:

            with self.subTest(rounds=rounds):

                with self.assertRaises(ValueError):

                    self.boundary.validate_boundary(
                        self.result,
                        rounds=rounds
                    )

        self.boundary.get_tile_id.assert_not_called()

    def test_position_outside_window(self):

        self.result["inside"] = (-1, 519)

        with self.assertRaises(ValueError):

            self.boundary.validate_boundary(
                self.result
            )

        self.boundary.get_tile_id.assert_not_called()


if __name__ == "__main__":

    unittest.main(verbosity=2)