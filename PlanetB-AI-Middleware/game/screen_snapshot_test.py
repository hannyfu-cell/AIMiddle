
import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from game.screen_snapshot import ScreenSnapshot


class ScreenSnapshotTest(unittest.TestCase):

    def setUp(self):

        self.directory = TemporaryDirectory()

        self.addCleanup(self.directory.cleanup)

        self.path = (
            Path(self.directory.name)
            / "scanned_tiles.json"
        )

        self.snapshot = ScreenSnapshot(self.path)

        self.scanner = Mock()

        self.tiles = {

            "-89.2,128.4": {

                "latitude": -89.2,

                "longitude": 128.4,

                "screen_points": [

                    {"x": 969, "y": 519}

                ]

            }

        }

        self.scanner.get_tiles.return_value = (
            self.tiles
        )

        self.scanner.get_status.return_value = {

            "status": "VALID",

            "tile_count": 1,

            "window_size": (1938, 1038),

            "created_at": "2026-12-13T11:11:10+00:00",

            "reason": None

        }

        self.scanner.screen_model.camera_reference = {

            1: (-88.0, 90.0),

            2: (-88.0, 151.9),

            3: (-89.2, 128.4),

            4: (-89.1, 89.5),

            5: (-89.1, 197.0)

        }

    def write_json(self, data):

        with open(
            self.path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(data, file)

    def test_01_save_snapshot(self):

        self.snapshot.save(self.scanner)

        self.assertTrue(self.path.exists())

    def test_02_load_snapshot(self):

        self.snapshot.save(self.scanner)

        data = self.snapshot.load()

        self.assertEqual(
            data["tiles"],
            self.tiles
        )

        self.assertEqual(
            data["tile_count"],
            1
        )

    def test_03_live_control_disabled(self):

        data = self.snapshot.save(
            self.scanner
        )

        self.assertIs(
            data["valid_for_live_control"],
            False
        )

    def test_04_metadata(self):

        self.snapshot.save(self.scanner)

        data = self.snapshot.load()

        self.assertEqual(
            data["schema_version"], 1
        )

        self.assertEqual(
            data["data_type"],
            "SCREEN_SNAPSHOT"
        )

        self.assertEqual(
            data["window_size"],
            [1938, 1038]
        )

        self.assertEqual(
            len(data["camera_reference"]),
            5
        )

        self.assertIsNotNone(
            data["created_at"]
        )

        self.assertIsNotNone(
            data["saved_at"]
        )

    def test_05_verified_data_requested(self):

        self.snapshot.save(self.scanner)

        self.scanner.get_tiles.assert_called_once()

    def test_06_invalid_screen_model(self):

        self.scanner.get_tiles.side_effect = (
            RuntimeError("Screen model is not valid!")
        )

        with self.assertRaises(RuntimeError):

            self.snapshot.save(self.scanner)

        self.assertFalse(self.path.exists())

    def test_07_existing_snapshot_preserved(self):

        self.snapshot.save(self.scanner)

        original = self.path.read_bytes()

        self.scanner.get_tiles.side_effect = (
            RuntimeError("Screen model is not valid!")
        )

        with self.assertRaises(RuntimeError):

            self.snapshot.save(self.scanner)

        self.assertEqual(
            self.path.read_bytes(),
            original
        )

    def test_08_unsafe_snapshot_rejected(self):

        data = self.snapshot.save(
            self.scanner
        )

        data["valid_for_live_control"] = True

        self.write_json(data)

        with self.assertRaises(ValueError):

            self.snapshot.load()

    def test_09_unsupported_version(self):

        data = self.snapshot.save(
            self.scanner
        )

        data["schema_version"] = 999

        self.write_json(data)

        with self.assertRaises(ValueError):

            self.snapshot.load()

    def test_10_legacy_format_rejected(self):

        self.write_json(self.tiles)

        with self.assertRaises(ValueError):

            self.snapshot.load()

    def test_11_temporary_file_removed(self):

        self.snapshot.save(self.scanner)

        temporary_path = self.path.with_suffix(
            self.path.suffix + ".tmp"
        )

        self.assertFalse(
            temporary_path.exists()
        )

    def test_12_snapshot_replacement(self):

        self.snapshot.save(self.scanner)

        self.scanner.get_tiles.return_value = {

            "-75.4,120.6": {

                "latitude": -75.4,

                "longitude": 120.6,

                "screen_points": [

                    {"x": 969, "y": 519}

                ]

            }

        }

        self.snapshot.save(self.scanner)

        data = self.snapshot.load()

        self.assertIn(
            "-75.4,120.6",
            data["tiles"]
        )

        self.assertNotIn(
            "-89.2,128.4",
            data["tiles"]
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
