import unittest

from copy import deepcopy

from game.edge_accumulator import EdgeAccumulator


class EdgeAccumulatorTest(unittest.TestCase):

    def setUp(self):

        self.accumulator = EdgeAccumulator()

        self.original_tile = (34.3, 187.7)

        self.camera_reference = {
            "point_1": (35.3, 185.6),
            "point_2": (35.3, 190.0),
            "point_3": (34.3, 187.7),
            "point_4": (33.2, 185.8),
            "point_5": (33.2, 189.6)
        }

        self.first_scan = {
            "original_tile": self.original_tile,
            "window_size": (1938, 1038),
            "start_position": (969, 519),

            "edge_groups": {
                (34.4, 187.6): {
                    "points": [(969.0, 483.5)]
                },
                (34.3, 188.0): {
                    "points": [(989.5, 498.5)]
                },
                (34.1, 187.9): {
                    "points": [
                        (980.5, 519.0),
                        (972.5, 522.5)
                    ]
                },
                (34.1, 187.6): {
                    "points": [
                        (969.0, 523.5),
                        (966.5, 521.5),
                        (960.5, 519.0)
                    ]
                },
                (34.3, 187.5): {
                    "points": [(949.5, 499.5)]
                }
            }
        }

        self.second_scan = {
            "original_tile": self.original_tile,
            "window_size": (1938, 1038),
            "start_position": (970, 511),

            "edge_groups": {
                (34.4, 187.8): {
                    "points": [
                        (970.0, 483.5),
                        (983.5, 497.5)
                    ]
                },
                (34.3, 188.0): {
                    "points": [(990.5, 511.0)]
                },
                (34.1, 187.9): {
                    "points": [(978.5, 519.5)]
                },
                (34.1, 187.6): {
                    "points": [
                        (970.0, 523.5),
                        (962.5, 518.5)
                    ]
                },
                (34.3, 187.5): {
                    "points": [(949.5, 511.0)]
                },
                (34.4, 187.6): {
                    "points": [(951.5, 492.5)]
                }
            }
        }

    def add_scan(self, scan):

        return self.accumulator.add_scan(
            grouped_result=scan,
            camera_reference=self.camera_reference,
            camera_verified=True
        )

    # ==========================================
    # INITIAL STATE
    # ==========================================

    def test_initial_state(self):

        result = self.accumulator.get_result()

        self.assertEqual(result["scan_count"], 0)
        self.assertEqual(result["detected_edges"], 0)
        self.assertEqual(result["unique_points"], 0)
        self.assertEqual(result["missing_edges"], 6)
        self.assertEqual(result["missing_points"], 18)

    # ==========================================
    # SCAN ACCUMULATION
    # ==========================================

    def test_first_scan(self):

        result = self.add_scan(self.first_scan)

        self.assertEqual(result["scan_count"], 1)
        self.assertEqual(result["detected_edges"], 5)
        self.assertEqual(result["unique_points"], 8)
        self.assertEqual(result["missing_edges"], 1)

    def test_combined_scans(self):

        self.add_scan(self.first_scan)

        result = self.add_scan(self.second_scan)

        self.assertEqual(result["scan_count"], 2)
        self.assertEqual(result["detected_edges"], 6)
        self.assertEqual(result["unique_points"], 16)

        self.assertTrue(
            result["all_edges_detected"]
        )

    def test_new_neighbor_detected(self):

        self.add_scan(self.first_scan)

        result = self.add_scan(self.second_scan)

        self.assertIn(
            (34.4, 187.8),
            result["edge_groups"]
        )

    def test_search_origins(self):

        self.add_scan(self.first_scan)

        result = self.add_scan(self.second_scan)

        self.assertEqual(
            result["search_origins"],
            [(969, 519), (970, 511)]
        )

    def test_duplicate_scan(self):

        self.add_scan(self.first_scan)

        result = self.add_scan(self.first_scan)

        self.assertEqual(result["unique_points"], 8)
        self.assertEqual(result["duplicate_points"], 8)

        self.assertEqual(
            result["total_received_points"], 16
        )

    def test_duplicate_origin(self):

        self.add_scan(self.first_scan)

        result = self.add_scan(self.first_scan)

        self.assertEqual(
            len(result["search_origins"]), 1
        )

    def test_missing_points(self):

        self.add_scan(self.first_scan)

        result = self.add_scan(self.second_scan)

        self.assertEqual(result["missing_points"], 4)

    def test_ready_edges(self):

        self.add_scan(self.first_scan)

        result = self.add_scan(self.second_scan)

        self.assertEqual(result["ready_edges"], 2)

        self.assertFalse(
            result["all_edges_have_enough_points"]
        )

    def test_group_point_count(self):

        self.add_scan(self.first_scan)

        result = self.add_scan(self.second_scan)

        group = result["edge_groups"][
            (34.1, 187.6)
        ]

        self.assertEqual(group["point_count"], 5)

    # ==========================================
    # GEOMETRY
    # ==========================================

    def test_point_span(self):

        points = [
            (0, 0),
            (3, 4),
            (6, 8)
        ]

        span = self.accumulator.calculate_point_span(
            points
        )

        self.assertAlmostEqual(span, 10.0)

    def test_single_point_span(self):

        span = self.accumulator.calculate_point_span(
            [(100, 100)]
        )

        self.assertEqual(span, 0.0)

    # ==========================================
    # SAFETY CHECKS
    # ==========================================

    def test_unverified_camera(self):

        with self.assertRaises(ValueError):

            self.accumulator.add_scan(
                self.first_scan,
                self.camera_reference,
                camera_verified=False
            )

    def test_missing_camera_reference(self):

        with self.assertRaises(ValueError):

            self.accumulator.add_scan(
                self.first_scan,
                None,
                camera_verified=True
            )

    def test_camera_reference_mismatch(self):

        self.add_scan(self.first_scan)

        changed_reference = deepcopy(
            self.camera_reference
        )

        changed_reference["point_1"] = (
            35.4, 185.7
        )

        with self.assertRaises(ValueError):

            self.accumulator.add_scan(
                self.second_scan,
                changed_reference,
                camera_verified=True
            )

    def test_original_tile_mismatch(self):

        self.add_scan(self.first_scan)

        invalid_scan = deepcopy(self.second_scan)

        invalid_scan["original_tile"] = (
            10.0, 20.0
        )

        with self.assertRaises(ValueError):

            self.add_scan(invalid_scan)

    def test_window_size_mismatch(self):

        self.add_scan(self.first_scan)

        invalid_scan = deepcopy(self.second_scan)

        invalid_scan["window_size"] = (
            1280, 720
        )

        with self.assertRaises(ValueError):

            self.add_scan(invalid_scan)

    def test_empty_groups(self):

        invalid_scan = deepcopy(self.first_scan)

        invalid_scan["edge_groups"] = {}

        with self.assertRaises(ValueError):

            self.add_scan(invalid_scan)

    def test_invalid_neighbor(self):

        invalid_scan = deepcopy(self.first_scan)

        invalid_scan["edge_groups"][
            self.original_tile
        ] = {
            "points": [(100, 100)]
        }

        with self.assertRaises(ValueError):

            self.add_scan(invalid_scan)

    def test_point_outside_window(self):

        invalid_scan = deepcopy(self.first_scan)

        invalid_scan["edge_groups"][
            (34.4, 187.6)
        ]["points"].append(
            (2000, 500)
        )

        with self.assertRaises(ValueError):

            self.add_scan(invalid_scan)

    def test_non_finite_point(self):

        invalid_scan = deepcopy(self.first_scan)

        invalid_scan["edge_groups"][
            (34.4, 187.6)
        ]["points"].append(
            (float("nan"), 500)
        )

        with self.assertRaises(ValueError):

            self.add_scan(invalid_scan)

    def test_conflicting_neighbor_assignment(self):

        self.add_scan(self.first_scan)

        invalid_scan = deepcopy(self.second_scan)

        invalid_scan["edge_groups"][
            (34.4, 187.8)
        ]["points"].append(
            (969.0, 483.5)
        )

        with self.assertRaises(ValueError):

            self.add_scan(invalid_scan)

    def test_failed_scan_preserves_data(self):

        self.add_scan(self.first_scan)

        before = self.accumulator.get_result()

        invalid_scan = deepcopy(self.second_scan)

        invalid_scan["edge_groups"][
            (34.4, 187.6)
        ]["points"].append(
            (-1, 500)
        )

        with self.assertRaises(ValueError):

            self.add_scan(invalid_scan)

        after = self.accumulator.get_result()

        self.assertEqual(before, after)

    def test_result_is_copy(self):

        result = self.add_scan(self.first_scan)

        result["edge_groups"].clear()

        current = self.accumulator.get_result()

        self.assertEqual(
            current["detected_edges"], 5
        )

    def test_camera_reference_is_copy(self):

        self.add_scan(self.first_scan)

        self.camera_reference["point_1"] = (
            10.0, 20.0
        )

        self.assertEqual(
            self.accumulator.camera_reference["point_1"],
            (35.3, 185.6)
        )

    def test_not_valid_for_live_control(self):

        result = self.add_scan(self.first_scan)

        self.assertFalse(
            result["valid_for_live_control"]
        )

    def test_reset(self):

        self.add_scan(self.first_scan)

        self.accumulator.reset()

        result = self.accumulator.get_result()

        self.assertEqual(result["scan_count"], 0)
        self.assertEqual(result["unique_points"], 0)
        self.assertEqual(result["detected_edges"], 0)

        self.assertIsNone(
            self.accumulator.camera_reference
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)