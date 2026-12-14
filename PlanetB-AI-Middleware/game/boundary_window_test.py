import unittest

from unittest.mock import Mock, patch

from game.tile_boundary import TileBoundary


class BoundaryWindowTest(unittest.TestCase):

    def setUp(self):

        with patch("game.tile_boundary.TileInfo"):

            self.boundary = TileBoundary()

        self.boundary.reference_window_size = (
            1938, 1038
        )

        self.boundary.get_window_size = Mock(
            return_value=(1938, 1038)
        )

        self.boundary.tile_info.get_tile_info = Mock(
            return_value={
                "latitude": 46.6,
                "longitude": 177.7
            }
        )

    def test_unchanged_window(self):

        result = self.boundary.get_tile_id(
            969, 519
        )

        self.assertEqual(
            result,
            (46.6, 177.7)
        )

    def test_resize_before_measurement(self):

        self.boundary.get_window_size.return_value = (
            1938, 834
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Window size changed"
        ):

            self.boundary.get_tile_id(969, 519)

        self.boundary.tile_info.get_tile_info.assert_not_called()

    def test_resize_during_measurement(self):

        self.boundary.get_window_size.side_effect = [
            (1938, 1038),
            (1938, 834)
        ]

        with self.assertRaisesRegex(
            RuntimeError,
            "Window size changed"
        ):

            self.boundary.get_tile_id(969, 519)

    def test_resize_with_recognition_failure(self):

        self.boundary.get_window_size.side_effect = [
            (1938, 1038),
            (1938, 834)
        ]

        self.boundary.tile_info.get_tile_info.side_effect = (
            ValueError("Invalid coordinates!")
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Window size changed"
        ):

            self.boundary.get_tile_id(969, 519)

    def test_recognition_failure_without_resize(self):

        self.boundary.tile_info.get_tile_info.side_effect = (
            ValueError("Invalid coordinates!")
        )

        with self.assertRaisesRegex(
            ValueError,
            "Invalid coordinates"
        ):

            self.boundary.get_tile_id(969, 519)


if __name__ == "__main__":

    unittest.main(verbosity=2)