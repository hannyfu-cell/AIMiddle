
import unittest

from unittest.mock import Mock
from game.screen_model import ScreenModel


class ScreenModelTest(unittest.TestCase):

    def setUp(self):

        self.model = ScreenModel()

        self.tracker = Mock()

        self.tracker.reference = {

            1: (-79.5, 89.5),
            2: (-79.5, 51.4),
            3: (-80.2, 45.5),
            4: (-80.8, 89.8),
            5: (-80.8, 51.8)

        }

        self.tracker.reference_window_size = (
            1938, 1038
        )

        self.tracker.get_window_size.return_value = (
            1938, 1038
        )

        self.tracker.check_camera.return_value = {

            "status": "STABLE"

        }

        self.tiles = {

            "-80.2,45.5": {

                "latitude": -80.2,

                "longitude": 45.5,

                "screen_points": [

                    {"x": 969, "y": 519}

                ]

            }

        }

    def create_valid_model(self):

        self.model.begin_scan()

        self.assertTrue(
            self.model.update(
                self.tiles,
                self.tracker
            )
        )

    def test_01_initial_status(self):

        self.assertEqual(
            self.model.status, "INVALID"
        )

        self.assertFalse(
            self.model.is_valid(self.tracker)
        )

    def test_02_begin_scan(self):

        self.model.begin_scan()

        self.assertEqual(
            self.model.status, "SCANNING"
        )

        self.assertEqual(self.model.tiles, {})

    def test_03_successful_scan(self):

        self.create_valid_model()

        self.assertEqual(
            self.model.status, "VALID"
        )

        self.assertEqual(
            len(self.model.tiles), 1
        )

    def test_04_get_tiles(self):

        self.create_valid_model()

        tiles = self.model.get_tiles(
            self.tracker
        )

        self.assertEqual(tiles, self.tiles)

    def test_05_camera_changed(self):

        self.create_valid_model()

        self.tracker.check_camera.return_value = {

            "status": "CHANGED"

        }

        self.assertFalse(
            self.model.is_valid(self.tracker)
        )

        self.assertEqual(
            self.model.status, "INVALID"
        )

        self.assertEqual(self.model.tiles, {})

    def test_06_camera_unknown(self):

        self.create_valid_model()

        self.tracker.check_camera.return_value = {

            "status": "UNKNOWN"

        }

        self.assertFalse(
            self.model.is_valid(self.tracker)
        )

        self.assertEqual(
            self.model.status, "INVALID"
        )

    def test_07_window_size_changed(self):

        self.create_valid_model()

        self.tracker.get_window_size.return_value = (
            1938, 834
        )

        self.assertFalse(
            self.model.is_valid(self.tracker)
        )

        self.assertEqual(
            self.model.status, "INVALID"
        )

    def test_08_reference_invalidated(self):

        self.create_valid_model()

        self.tracker.reference = None

        self.assertFalse(
            self.model.is_valid(self.tracker)
        )

        self.assertEqual(
            self.model.status, "INVALID"
        )

    def test_09_invalid_data_access(self):

        with self.assertRaises(RuntimeError):

            self.model.get_tiles(self.tracker)

    def test_10_empty_scan(self):

        self.model.begin_scan()

        self.assertFalse(
            self.model.update({}, self.tracker)
        )

        self.assertEqual(
            self.model.status, "INVALID"
        )

    def test_11_new_scan_clears_old_data(self):

        self.create_valid_model()

        self.model.begin_scan()

        self.assertEqual(
            self.model.status, "SCANNING"
        )

        self.assertEqual(self.model.tiles, {})

    def test_12_data_copy(self):

        self.create_valid_model()

        tiles = self.model.get_tiles(
            self.tracker
        )

        tiles.clear()

        self.assertEqual(
            len(self.model.tiles), 1
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
