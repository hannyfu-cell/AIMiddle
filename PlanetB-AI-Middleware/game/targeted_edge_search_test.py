import unittest

from math import hypot
from copy import deepcopy

from game.targeted_edge_search import TargetedEdgeSearch


class TargetedEdgeSearchTest(unittest.TestCase):

    def setUp(self):

        self.search = TargetedEdgeSearch()

        self.original_tile = (34.3, 187.7)
        self.neighbor_tile = (34.3, 187.5)

        self.window_size = (1938, 1038)

        self.interior_point = (970, 511)

        self.points = [
            (949.5, 499.5),
            (949.5, 511.0)
        ]

        self.accumulated_result = {
            "original_tile": self.original_tile,
            "window_size": self.window_size,
            "unexpected_edge_count": False,

            "edge_groups": {
                (34.4, 187.6): {
                    "points": [
                        (969.0, 483.5),
                        (951.5, 492.5)
                    ],
                    "enough_points": False
                },

                (34.3, 188.0): {
                    "points": [
                        (989.5, 498.5),
                        (990.5, 511.0)
                    ],
                    "enough_points": False
                },

                (34.1, 187.9): {
                    "points": [
                        (980.5, 519.0),
                        (972.5, 522.5),
                        (978.5, 519.5)
                    ],
                    "enough_points": True
                },

                (34.1, 187.6): {
                    "points": [
                        (969.0, 523.5),
                        (966.5, 521.5),
                        (960.5, 519.0),
                        (970.0, 523.5),
                        (961.5, 519.5)
                    ],
                    "enough_points": True
                },

                (34.3, 187.5): {
                    "points": self.points,
                    "enough_points": False
                },

                (34.4, 187.8): {
                    "points": [
                        (970.0, 483.5),
                        (988.5, 492.5)
                    ],
                    "enough_points": False
                }
            }
        }

    def create_plan(self, **overrides):

        arguments = {
            "original_tile": self.original_tile,
            "neighbor_tile": self.neighbor_tile,
            "points": self.points,
            "interior_point": self.interior_point,
            "window_size": self.window_size,
            "offset": 5.0
        }

        arguments.update(overrides)

        return self.search.create_search_plan(
            **arguments
        )

    # ==========================================
    # FARTHEST POINTS
    # ==========================================

    def test_farthest_points(self):

        result = self.search.find_farthest_points(
            [(0, 0), (3, 4), (6, 8)]
        )

        self.assertEqual(
            result,
            ((0, 0), (6, 8))
        )

    def test_duplicate_points(self):

        result = self.search.find_farthest_points(
            [(0, 0), (0, 0), (6, 8)]
        )

        self.assertEqual(
            result,
            ((0, 0), (6, 8))
        )

    def test_single_point(self):

        with self.assertRaises(ValueError):

            self.search.find_farthest_points(
                [(100, 100)]
            )

    def test_empty_points(self):

        with self.assertRaises(ValueError):

            self.search.find_farthest_points([])

    def test_identical_points(self):

        with self.assertRaises(ValueError):

            self.search.find_farthest_points(
                [(100, 100), (100, 100)]
            )

    def test_points_too_close(self):

        with self.assertRaises(ValueError):

            self.search.find_farthest_points(
                [(100, 100), (101, 100)]
            )

    # ==========================================
    # MIDPOINT AND TANGENT
    # ==========================================

    def test_midpoint(self):

        result = self.search.calculate_midpoint(
            self.points[0],
            self.points[1]
        )

        self.assertEqual(
            result,
            (949.5, 505.25)
        )

    def test_horizontal_tangent(self):

        result = self.search.calculate_tangent(
            (0, 0),
            (10, 0)
        )

        self.assertEqual(result, (1.0, 0.0))

    def test_vertical_tangent(self):

        result = self.search.calculate_tangent(
            (0, 0),
            (0, 10)
        )

        self.assertEqual(result, (0.0, 1.0))

    def test_diagonal_tangent(self):

        tx, ty = self.search.calculate_tangent(
            (0, 0),
            (3, 4)
        )

        self.assertAlmostEqual(tx, 0.6)
        self.assertAlmostEqual(ty, 0.8)

    def test_normalized_tangent(self):

        tangent = self.search.calculate_tangent(
            (10, 20),
            (30, 50)
        )

        self.assertAlmostEqual(
            hypot(*tangent),
            1.0
        )

    def test_zero_length_tangent(self):

        with self.assertRaises(ValueError):

            self.search.calculate_tangent(
                (100, 100),
                (100, 100)
            )

    # ==========================================
    # OUTWARD NORMAL
    # ==========================================

    def test_left_outward_normal(self):

        normal = self.search.calculate_outward_normal(
            tangent=(0, 1),
            midpoint=(100, 100),
            interior_point=(120, 100)
        )

        self.assertEqual(normal, (-1, 0))

    def test_right_outward_normal(self):

        normal = self.search.calculate_outward_normal(
            tangent=(0, 1),
            midpoint=(100, 100),
            interior_point=(80, 100)
        )

        self.assertEqual(normal, (1, 0))

    def test_top_outward_normal(self):

        normal = self.search.calculate_outward_normal(
            tangent=(1, 0),
            midpoint=(100, 100),
            interior_point=(100, 120)
        )

        self.assertEqual(normal, (0, -1))

    def test_bottom_outward_normal(self):

        normal = self.search.calculate_outward_normal(
            tangent=(1, 0),
            midpoint=(100, 100),
            interior_point=(100, 80)
        )

        self.assertEqual(normal, (0, 1))

    def test_normal_perpendicular_to_tangent(self):

        tangent = (0.6, 0.8)

        normal = self.search.calculate_outward_normal(
            tangent=tangent,
            midpoint=(100, 100),
            interior_point=(110, 100)
        )

        dot_product = (
            tangent[0] * normal[0]
            + tangent[1] * normal[1]
        )

        self.assertAlmostEqual(dot_product, 0.0)

    def test_normalized_normal(self):

        normal = self.search.calculate_outward_normal(
            tangent=(0.6, 0.8),
            midpoint=(100, 100),
            interior_point=(110, 100)
        )

        self.assertAlmostEqual(
            hypot(*normal),
            1.0
        )

    def test_ambiguous_normal_orientation(self):

        with self.assertRaises(ValueError):

            self.search.calculate_outward_normal(
                tangent=(1, 0),
                midpoint=(100, 100),
                interior_point=(120, 100)
            )

    # ==========================================
    # SEARCH PLAN
    # ==========================================

    def test_real_boundary_search_plan(self):

        result = self.create_plan()

        self.assertEqual(
            result["midpoint"],
            (949.5, 505.25)
        )

        self.assertEqual(
            result["search_start"],
            (954, 505)
        )

        self.assertEqual(
            result["search_end"],
            (944, 505)
        )

        self.assertEqual(
            result["normal"],
            (-1.0, 0.0)
        )

    def test_search_offset(self):

        result = self.create_plan(offset=10.0)

        self.assertEqual(
            result["search_start"],
            (960, 505)
        )

        self.assertEqual(
            result["search_end"],
            (940, 505)
        )

    def test_reversed_boundary_points(self):

        first = self.create_plan()

        second = self.create_plan(
            points=list(reversed(self.points))
        )

        self.assertEqual(
            first["normal"],
            second["normal"]
        )

        self.assertEqual(
            first["search_start"],
            second["search_start"]
        )

        self.assertEqual(
            first["search_end"],
            second["search_end"]
        )

    def test_invalid_offset(self):

        for offset in [
            0,
            -5,
            float("nan"),
            float("inf")
        ]:

            with self.subTest(offset=offset):

                with self.assertRaises(ValueError):

                    self.create_plan(offset=offset)

    def test_identical_neighbor_tile(self):

        with self.assertRaises(ValueError):

            self.create_plan(
                neighbor_tile=self.original_tile
            )

    def test_interior_point_outside_window(self):

        with self.assertRaises(ValueError):

            self.create_plan(
                interior_point=(-1, 500)
            )

    def test_boundary_point_outside_window(self):

        with self.assertRaises(ValueError):

            self.create_plan(
                points=[
                    (-1, 500),
                    (100, 500)
                ]
            )

    def test_search_end_outside_window(self):

        with self.assertRaises(ValueError):

            self.create_plan(
                points=[
                    (1, 100),
                    (1, 120)
                ],
                interior_point=(10, 110),
                offset=5.0
            )

    def test_identical_rounded_search_positions(self):

        with self.assertRaises(ValueError):

            self.create_plan(
                points=[
                    (100, 100),
                    (100, 120)
                ],
                interior_point=(110, 110),
                offset=0.1
            )

    def test_search_plan_safety_flags(self):

        result = self.create_plan()

        self.assertTrue(
            result["requires_live_validation"]
        )

        self.assertFalse(
            result["valid_for_live_control"]
        )

    # ==========================================
    # MULTIPLE SEARCH PLANS
    # ==========================================

    def test_four_missing_edges(self):

        result = self.search.create_search_plans(
            self.accumulated_result,
            self.interior_point
        )

        self.assertEqual(
            result["planned_edges"], 4
        )

        self.assertEqual(
            result["skipped_edges"], 0
        )

    def test_ready_edges_not_planned(self):

        result = self.search.create_search_plans(
            self.accumulated_result,
            self.interior_point
        )

        self.assertNotIn(
            (34.1, 187.9),
            result["plans"]
        )

        self.assertNotIn(
            (34.1, 187.6),
            result["plans"]
        )

    def test_insufficient_points_skipped(self):

        data = deepcopy(
            self.accumulated_result
        )

        data["edge_groups"][
            (34.3, 187.5)
        ]["points"] = [
            (949.5, 499.5)
        ]

        result = self.search.create_search_plans(
            data,
            self.interior_point
        )

        self.assertEqual(
            result["planned_edges"], 3
        )

        self.assertEqual(
            result["skipped_edges"], 1
        )

        self.assertIn(
            (34.3, 187.5),
            result["skipped"]
        )

    def test_unexpected_edge_count(self):

        data = deepcopy(
            self.accumulated_result
        )

        data["unexpected_edge_count"] = True

        with self.assertRaises(ValueError):

            self.search.create_search_plans(
                data,
                self.interior_point
            )

    def test_missing_accumulated_data(self):

        data = deepcopy(
            self.accumulated_result
        )

        data["original_tile"] = None

        with self.assertRaises(ValueError):

            self.search.create_search_plans(
                data,
                self.interior_point
            )

    def test_all_edges_ready(self):

        data = deepcopy(
            self.accumulated_result
        )

        for group in data["edge_groups"].values():

            group["enough_points"] = True

        result = self.search.create_search_plans(
            data,
            self.interior_point
        )

        self.assertEqual(
            result["planned_edges"], 0
        )

        self.assertEqual(
            result["skipped_edges"], 0
        )

    def test_input_data_unchanged(self):

        before = deepcopy(
            self.accumulated_result
        )

        self.search.create_search_plans(
            self.accumulated_result,
            self.interior_point
        )

        self.assertEqual(
            before,
            self.accumulated_result
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)