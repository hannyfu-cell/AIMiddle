import unittest

from unittest.mock import Mock, patch

from game.tile_boundary import TileBoundary


class SharedCameraBoundaryTest(unittest.TestCase):

    DIRECTIONS = {
        "TOP": (0, -1),
        "TOP_RIGHT": (1, -1),
        "RIGHT": (1, 0),
        "BOTTOM_RIGHT": (1, 1),
        "BOTTOM": (0, 1),
        "BOTTOM_LEFT": (-1, 1),
        "LEFT": (-1, 0),
        "TOP_LEFT": (-1, -1)
    }

    ORIGINAL_TILE = (33.3, 187.8)
    NEIGHBOR_TILE = (33.5, 187.7)

    def setUp(self):

        with patch("game.tile_boundary.TileInfo"):

            self.boundary = TileBoundary()

        self.boundary.get_window_size = Mock(
            return_value=(1938, 1038)
        )

        self.tracker = Mock()

        self.tracker.reference_window_size = (
            1938, 1038
        )

        self.tracker.points = [
            (100, 100),
            (200, 100),
            (300, 300),
            (100, 500),
            (200, 500)
        ]

        self.tracker.reference = {
            point: self.ORIGINAL_TILE
            for point in self.tracker.points
        }

        self.tracker.set_reference.return_value = True

        self.tracker.check_camera.return_value = {
            "status": "STABLE",
            "reason": "All reference points match"
        }

        self.boundary.camera_tracker = self.tracker

        self.boundary.get_tile_id = Mock(
            side_effect=self.simulate_tile
        )

    def simulate_tile(self, x, y):

        if (
            abs(x - 969) <= 20
            and abs(y - 519) <= 20
        ):

            return self.ORIGINAL_TILE

        return self.NEIGHBOR_TILE

    def run_search(self):

        return self.boundary.find_boundaries(
            x=969,
            y=519,
            directions=self.DIRECTIONS,
            step=5,
            max_steps=100,
            validation_rounds=3,
            check_interval=10
        )

    def test_eight_directions(self):

        result = self.run_search()

        self.assertEqual(
            result["direction_count"], 8
        )

        self.assertEqual(
            set(result["boundaries"]),
            set(self.DIRECTIONS)
        )

        self.assertEqual(
            result["original_tile"],
            self.ORIGINAL_TILE
        )

        for name, (dx, dy) in self.DIRECTIONS.items():

            boundary = result["boundaries"][name]

            expected_inside = (
                969 + dx * 20,
                519 + dy * 20
            )

            expected_outside = (
                969 + dx * 21,
                519 + dy * 21
            )

            self.assertEqual(
                boundary["inside"],
                expected_inside
            )

            self.assertEqual(
                boundary["outside"],
                expected_outside
            )

            self.assertEqual(
                boundary["precision"], 1
            )

            self.assertTrue(
                boundary["validated"]
            )

            self.assertTrue(
                boundary["camera_verified"]
            )

    def test_single_camera_reference(self):

        self.run_search()

        self.tracker.set_reference.assert_called_once()

    def test_camera_movement_aborts_search(self):

        self.tracker.check_camera.side_effect = [
            {"status": "STABLE"},
            {"status": "STABLE"},
            {"status": "STABLE"},
            {
                "status": "CHANGED",
                "reason": "Camera moved"
            }
        ]

        with self.assertRaisesRegex(
            RuntimeError,
            "Camera CHANGED"
        ):

            self.run_search()

        self.assertEqual(
            self.tracker.check_camera.call_count,
            4
        )

        self.tracker.invalidate_reference.assert_called_once()

    def test_validation_failure_aborts_search(self):

        original_validation = (
            self.boundary.validate_boundary
        )

        self.boundary.validate_boundary = Mock(
            side_effect=[
                6,
                RuntimeError(
                    "Boundary validation failed!"
                )
            ]
        )

        try:

            with self.assertRaisesRegex(
                RuntimeError,
                "Boundary validation failed"
            ):

                self.run_search()

            self.assertEqual(
                self.boundary.validate_boundary.call_count,
                2
            )

        finally:

            self.boundary.validate_boundary = (
                original_validation
            )

        self.tracker.invalidate_reference.assert_called_once()

    def test_reference_released_after_success(self):

        self.run_search()

        self.tracker.invalidate_reference.assert_called_once()

        self.assertIsNone(
            self.boundary.reference_window_size
        )

    def test_reference_released_after_failure(self):

        self.tracker.set_reference.return_value = False

        with self.assertRaisesRegex(
            RuntimeError,
            "Could not create camera reference"
        ):

            self.run_search()

        self.tracker.invalidate_reference.assert_called_once()

        self.assertIsNone(
            self.boundary.reference_window_size
        )

        self.boundary.get_tile_id.assert_not_called()

    def test_measurement_statistics(self):

        result = self.run_search()

        boundaries = result["boundaries"]

        reference_samples = sum(
            boundary["camera_reference_samples"]
            for boundary in boundaries.values()
        )

        self.assertEqual(
            reference_samples, 5
        )

        self.assertEqual(
            result["camera_reference_samples"], 5
        )

        self.assertEqual(
            result["camera_checks"], 24
        )

        self.assertEqual(
            self.tracker.check_camera.call_count,
            24
        )

        self.assertEqual(
            result["camera_verification_samples"],
            120
        )

        for boundary in boundaries.values():

            self.assertEqual(
                boundary["camera_checks"], 3
            )

            self.assertEqual(
                boundary["camera_verification_samples"],
                15
            )

        expected_total = (
            self.boundary.get_tile_id.call_count
            + 5
            + 120
        )

        self.assertEqual(
            result["total_coordinate_samples"],
            expected_total
        )

    def test_single_direction_compatibility(self):

        result = self.boundary.find_boundary(
            x=969,
            y=519,
            dx=1,
            dy=0
        )

        self.assertEqual(
            result["inside"],
            (989, 519)
        )

        self.assertEqual(
            result["outside"],
            (990, 519)
        )

        self.assertEqual(
            result["precision"], 1
        )

        self.assertTrue(
            result["validated"]
        )

        self.assertTrue(
            result["camera_verified"]
        )

        self.assertEqual(
            result["camera_reference_samples"],
            5
        )

        self.tracker.set_reference.assert_called_once()

        self.tracker.invalidate_reference.assert_called_once()


if __name__ == "__main__":

    unittest.main(verbosity=2)