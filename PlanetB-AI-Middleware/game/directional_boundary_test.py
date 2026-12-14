import unittest

from math import sqrt, dist

from game.directional_boundary import DirectionalBoundary


class DirectionalBoundaryTest(unittest.TestCase):

    def setUp(self):

        self.boundary = DirectionalBoundary()

        self.window_size = (1938, 1038)

    # ==========================================
    # HORIZONTAL LINES
    # ==========================================

    def test_horizontal_right(self):

        points = self.boundary.generate_line_points(
            (10, 20),
            (15, 20)
        )

        self.assertEqual(
            points,
            [(x, 20) for x in range(10, 16)]
        )

    def test_horizontal_left(self):

        points = self.boundary.generate_line_points(
            (15, 20),
            (10, 20)
        )

        self.assertEqual(
            points,
            [(x, 20) for x in range(15, 9, -1)]
        )

    # ==========================================
    # VERTICAL LINES
    # ==========================================

    def test_vertical_down(self):

        points = self.boundary.generate_line_points(
            (10, 20),
            (10, 25)
        )

        self.assertEqual(
            points,
            [(10, y) for y in range(20, 26)]
        )

    def test_vertical_up(self):

        points = self.boundary.generate_line_points(
            (10, 25),
            (10, 20)
        )

        self.assertEqual(
            points,
            [(10, y) for y in range(25, 19, -1)]
        )

    # ==========================================
    # DIAGONAL LINES
    # ==========================================

    def test_diagonal_down_right(self):

        points = self.boundary.generate_line_points(
            (10, 10),
            (15, 15)
        )

        self.assertEqual(
            points,
            [(10 + i, 10 + i) for i in range(6)]
        )

    def test_diagonal_up_right(self):

        points = self.boundary.generate_line_points(
            (10, 10),
            (15, 5)
        )

        self.assertEqual(
            points,
            [(10 + i, 10 - i) for i in range(6)]
        )

    def test_diagonal_down_left(self):

        points = self.boundary.generate_line_points(
            (10, 10),
            (5, 15)
        )

        self.assertEqual(
            points,
            [(10 - i, 10 + i) for i in range(6)]
        )

    def test_diagonal_up_left(self):

        points = self.boundary.generate_line_points(
            (10, 10),
            (5, 5)
        )

        self.assertEqual(
            points,
            [(10 - i, 10 - i) for i in range(6)]
        )

    # ==========================================
    # ARBITRARY DIRECTIONS
    # ==========================================

    def test_shallow_slope(self):

        points = self.boundary.generate_line_points(
            (10, 10),
            (17, 13)
        )

        self.assertEqual(
            points,
            [
                (10, 10),
                (11, 10),
                (12, 11),
                (13, 11),
                (14, 12),
                (15, 12),
                (16, 13),
                (17, 13)
            ]
        )

    def test_steep_slope(self):

        points = self.boundary.generate_line_points(
            (10, 10),
            (13, 17)
        )

        self.assertEqual(
            points,
            [
                (10, 10),
                (10, 11),
                (11, 12),
                (11, 13),
                (12, 14),
                (12, 15),
                (13, 16),
                (13, 17)
            ]
        )

    def test_all_octants(self):

        start = (100, 100)

        directions = [
            (7, 3),
            (3, 7),
            (-3, 7),
            (-7, 3),
            (-7, -3),
            (-3, -7),
            (3, -7),
            (7, -3)
        ]

        for dx, dy in directions:

            with self.subTest(direction=(dx, dy)):

                end = (
                    start[0] + dx,
                    start[1] + dy
                )

                points = (
                    self.boundary.generate_line_points(
                        start,
                        end
                    )
                )

                self.assertEqual(points[0], start)
                self.assertEqual(points[-1], end)

                self.assertEqual(
                    len(points),
                    max(abs(dx), abs(dy)) + 1
                )

                self.assertTrue(
                    self.boundary.validate_line_points(
                        points,
                        self.window_size
                    )
                )

    def test_no_duplicate_points(self):

        points = self.boundary.generate_line_points(
            (100, 100),
            (117, 109)
        )

        self.assertEqual(
            len(points),
            len(set(points))
        )

    def test_adjacent_points(self):

        points = self.boundary.generate_line_points(
            (100, 100),
            (117, 109)
        )

        for previous, current in zip(
            points,
            points[1:]
        ):

            dx = abs(current[0] - previous[0])
            dy = abs(current[1] - previous[1])

            self.assertEqual(max(dx, dy), 1)

    def test_single_pixel_line(self):

        points = self.boundary.generate_line_points(
            (100, 100),
            (100, 100)
        )

        self.assertEqual(
            points,
            [(100, 100)]
        )

    # ==========================================
    # POINT VALIDATION
    # ==========================================

    def test_valid_tuple(self):

        self.assertEqual(
            self.boundary.validate_point((10, 20)),
            (10, 20)
        )

    def test_valid_list(self):

        self.assertEqual(
            self.boundary.validate_point([10, 20]),
            (10, 20)
        )

    def test_invalid_point_type(self):

        for point in [None, 10, "10,20"]:

            with self.subTest(point=point):

                with self.assertRaises(ValueError):

                    self.boundary.validate_point(point)

    def test_invalid_point_length(self):

        for point in [(), (10,), (10, 20, 30)]:

            with self.subTest(point=point):

                with self.assertRaises(ValueError):

                    self.boundary.validate_point(point)

    def test_float_coordinates(self):

        with self.assertRaises(ValueError):

            self.boundary.validate_point(
                (10.5, 20)
            )

    def test_boolean_coordinates(self):

        with self.assertRaises(ValueError):

            self.boundary.validate_point(
                (True, 20)
            )

    # ==========================================
    # LINE VALIDATION
    # ==========================================

    def test_empty_line(self):

        with self.assertRaises(ValueError):

            self.boundary.validate_line_points(
                [],
                self.window_size
            )

    def test_invalid_window_size(self):

        for size in [(0, 100), (100, 0), (-1, 100)]:

            with self.subTest(size=size):

                with self.assertRaises(ValueError):

                    self.boundary.validate_line_points(
                        [(10, 10)],
                        size
                    )

    def test_point_outside_window(self):

        with self.assertRaises(ValueError):

            self.boundary.validate_line_points(
                [(1938, 500)],
                self.window_size
            )

    def test_negative_coordinates(self):

        with self.assertRaises(ValueError):

            self.boundary.validate_line_points(
                [(-1, 500)],
                self.window_size
            )

    def test_duplicate_line_points(self):

        with self.assertRaises(ValueError):

            self.boundary.validate_line_points(
                [(10, 10), (10, 10)],
                self.window_size
            )

    def test_non_adjacent_line_points(self):

        with self.assertRaises(ValueError):

            self.boundary.validate_line_points(
                [(10, 10), (12, 10)],
                self.window_size
            )

    def test_window_border_points(self):

        result = self.boundary.validate_line_points(
            [(1936, 1037), (1937, 1037)],
            self.window_size
        )

        self.assertTrue(result)

    # ==========================================
    # COMPLETE LINE CREATION
    # ==========================================

    def test_real_search_line(self):

        result = self.boundary.create_line(
            start=(954, 505),
            end=(944, 505),
            window_size=self.window_size
        )

        self.assertEqual(result["point_count"], 11)
        self.assertEqual(result["raster_steps"], 10)

        self.assertEqual(
            result["direct_distance_pixels"],
            10.0
        )

        self.assertEqual(
            result["raster_length_pixels"],
            10.0
        )

    def test_diagonal_length(self):

        result = self.boundary.create_line(
            start=(10, 10),
            end=(15, 15),
            window_size=self.window_size
        )

        expected_length = round(
            5 * sqrt(2),
            4
        )

        self.assertEqual(
            result["raster_length_pixels"],
            expected_length
        )

        self.assertEqual(
            result["direct_distance_pixels"],
            expected_length
        )

    def test_arbitrary_raster_length(self):

        result = self.boundary.create_line(
            start=(10, 10),
            end=(17, 13),
            window_size=self.window_size
        )

        expected_length = round(
            4 + 3 * sqrt(2),
            4
        )

        self.assertEqual(
            result["raster_length_pixels"],
            expected_length
        )

        self.assertEqual(
            result["direct_distance_pixels"],
            round(dist((10, 10), (17, 13)), 4)
        )

        self.assertGreaterEqual(
            result["raster_length_pixels"],
            result["direct_distance_pixels"]
        )

    def test_identical_start_and_end(self):

        with self.assertRaises(ValueError):

            self.boundary.create_line(
                start=(100, 100),
                end=(100, 100),
                window_size=self.window_size
            )

    def test_line_outside_window(self):

        with self.assertRaises(ValueError):

            self.boundary.create_line(
                start=(1935, 500),
                end=(1940, 500),
                window_size=self.window_size
            )

    def test_line_safety_flags(self):

        result = self.boundary.create_line(
            start=(100, 100),
            end=(110, 105),
            window_size=self.window_size
        )

        self.assertTrue(result["validated"])

        self.assertTrue(
            result["requires_live_validation"]
        )

        self.assertFalse(
            result["valid_for_live_control"]
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)