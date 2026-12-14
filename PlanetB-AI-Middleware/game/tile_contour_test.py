import unittest

from game.tile_contour import TileContour


class TileContourTest(unittest.TestCase):

    def setUp(self):

        self.contour = TileContour()
        self.original_tile = (33.3, 187.8)

        measurements = [
            ("TOP", (969, 473), (969, 472),
             (33.5, 187.7)),

            ("TOP_RIGHT", (1008, 480), (1009, 479),
             (33.5, 187.9)),

            ("RIGHT", (1002, 519), (1003, 519),
             (33.2, 187.9)),

            ("BOTTOM_RIGHT", (972, 522), (973, 523),
             (33.2, 187.7)),

            ("BOTTOM", (969, 520), (969, 521),
             (33.2, 187.7)),

            ("BOTTOM_LEFT", (968, 520), (967, 521),
             (33.2, 187.7)),

            ("LEFT", (966, 519), (965, 519),
             (33.2, 187.7)),

            ("TOP_LEFT", (949, 499), (948, 498),
             (33.3, 187.6))
        ]

        boundaries = {}

        for direction, inside, outside, neighbor in measurements:

            boundaries[direction] = {
                "inside": inside,
                "outside": outside,
                "original_tile": self.original_tile,
                "neighbor_tile": neighbor,
                "precision": 1,
                "validated": True,
                "camera_verified": True
            }

        self.boundary_result = {
            "original_tile": self.original_tile,
            "start_position": (969, 519),
            "window_size": (1938, 1038),
            "validated": True,
            "camera_verified": True,
            "boundaries": boundaries
        }

    def group_points(self):

        return self.contour.group_boundary_points(
            self.boundary_result
        )

    # ==========================================
    # EDGE GROUPING TESTS
    # ==========================================

    def test_detected_edges(self):

        result = self.group_points()

        self.assertEqual(
            result["detected_edges"], 5
        )

    def test_expected_edges(self):

        result = self.group_points()

        self.assertEqual(
            result["expected_edges"], 6
        )

    def test_missing_edge(self):

        result = self.group_points()

        self.assertEqual(
            result["missing_edges"], 1
        )

        self.assertFalse(
            result["all_edges_detected"]
        )

    def test_all_measurement_points_preserved(self):

        result = self.group_points()

        total_points = sum(
            group["point_count"]
            for group in result["edge_groups"].values()
        )

        self.assertEqual(total_points, 8)

    def test_neighbor_grouping(self):

        result = self.group_points()

        group = result["edge_groups"][
            (33.2, 187.7)
        ]

        self.assertEqual(
            group["point_count"], 4
        )

        self.assertEqual(
            set(group["directions"]),
            {
                "BOTTOM_RIGHT",
                "BOTTOM",
                "BOTTOM_LEFT",
                "LEFT"
            }
        )

    def test_midpoint_calculation(self):

        result = self.group_points()

        group = result["edge_groups"][
            (33.5, 187.7)
        ]

        self.assertEqual(
            group["points"],
            [(969.0, 472.5)]
        )

    def test_enough_points(self):

        result = self.group_points()

        groups = result["edge_groups"]

        self.assertTrue(
            groups[(33.2, 187.7)]["enough_points"]
        )

        self.assertFalse(
            groups[(33.5, 187.7)]["enough_points"]
        )

    def test_duplicate_points(self):

        boundaries = self.boundary_result["boundaries"]

        boundaries["DUPLICATE"] = dict(
            boundaries["TOP"]
        )

        result = self.group_points()

        group = result["edge_groups"][
            (33.5, 187.7)
        ]

        self.assertEqual(
            group["point_count"], 1
        )

    def test_six_detected_edges(self):

        boundaries = self.boundary_result["boundaries"]

        boundaries["LEFT"]["neighbor_tile"] = (
            33.3, 187.5
        )

        result = self.group_points()

        self.assertEqual(
            result["detected_edges"], 6
        )

        self.assertEqual(
            result["missing_edges"], 0
        )

        self.assertTrue(
            result["all_edges_detected"]
        )

    def test_unexpected_edge_count(self):

        boundaries = self.boundary_result["boundaries"]

        boundaries["LEFT"]["neighbor_tile"] = (
            33.3, 187.5
        )

        boundaries["BOTTOM"]["neighbor_tile"] = (
            33.1, 187.8
        )

        result = self.group_points()

        self.assertEqual(
            result["detected_edges"], 7
        )

        self.assertTrue(
            result["unexpected_edge_count"]
        )

        self.assertFalse(
            result["all_edges_detected"]
        )

    # ==========================================
    # VALIDATION TESTS
    # ==========================================

    def test_unvalidated_result(self):

        self.boundary_result["validated"] = False

        with self.assertRaises(ValueError):

            self.group_points()

    def test_unverified_camera(self):

        self.boundary_result["camera_verified"] = False

        with self.assertRaises(ValueError):

            self.group_points()

    def test_unvalidated_boundary(self):

        self.boundary_result["boundaries"]["TOP"][
            "validated"
        ] = False

        with self.assertRaises(ValueError):

            self.group_points()

    def test_unverified_boundary_camera(self):

        self.boundary_result["boundaries"]["TOP"][
            "camera_verified"
        ] = False

        with self.assertRaises(ValueError):

            self.group_points()

    def test_original_tile_mismatch(self):

        self.boundary_result["boundaries"]["TOP"][
            "original_tile"
        ] = (10.0, 20.0)

        with self.assertRaises(ValueError):

            self.group_points()

    def test_invalid_precision(self):

        self.boundary_result["boundaries"]["TOP"][
            "precision"
        ] = 5

        with self.assertRaises(ValueError):

            self.group_points()

    def test_invalid_neighbor(self):

        self.boundary_result["boundaries"]["TOP"][
            "neighbor_tile"
        ] = self.original_tile

        with self.assertRaises(ValueError):

            self.group_points()

    def test_not_valid_for_live_control(self):

        result = self.group_points()

        self.assertFalse(
            result["valid_for_live_control"]
        )

    # ==========================================
    # SEARCH ORIGIN TESTS
    # ==========================================

    def test_search_origin(self):

        result = self.group_points()

        origin = self.contour.calculate_search_origin(
            result
        )

        self.assertEqual(origin, (975, 506))

    def test_search_origin_symmetric(self):

        result = {
            "edge_groups": {
                "A": {
                    "points": [(100, 80)]
                },
                "B": {
                    "points": [(120, 100)]
                },
                "C": {
                    "points": [(100, 120)]
                },
                "D": {
                    "points": [(80, 100)]
                }
            }
        }

        origin = self.contour.calculate_search_origin(
            result
        )

        self.assertEqual(origin, (100, 100))

    def test_search_origin_unequal_groups(self):

        result = {
            "edge_groups": {
                "A": {
                    "points": [
                        (100, 100),
                        (120, 100)
                    ]
                },
                "B": {
                    "points": [(110, 130)]
                }
            }
        }

        origin = self.contour.calculate_search_origin(
            result
        )

        self.assertEqual(origin, (110, 110))

    def test_search_origin_single_point(self):

        result = {
            "edge_groups": {
                "A": {
                    "points": [(100, 200)]
                }
            }
        }

        origin = self.contour.calculate_search_origin(
            result
        )

        self.assertEqual(origin, (100, 200))

    def test_search_origin_empty_groups(self):

        result = {
            "edge_groups": {}
        }

        with self.assertRaises(ValueError):

            self.contour.calculate_search_origin(
                result
            )

    def test_search_origin_integer_coordinates(self):

        result = self.group_points()

        x, y = self.contour.calculate_search_origin(
            result
        )

        self.assertIsInstance(x, int)
        self.assertIsInstance(y, int)


if __name__ == "__main__":

    unittest.main(verbosity=2)