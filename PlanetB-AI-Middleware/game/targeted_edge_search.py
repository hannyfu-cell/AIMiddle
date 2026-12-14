from math import dist, hypot, isfinite


class TargetedEdgeSearch:

    DEFAULT_SEARCH_OFFSET = 5.0

    MIN_POINT_SPAN = 2.0

    def find_farthest_points(self, points):

        unique_points = list(
            dict.fromkeys(
                tuple(point) for point in points
            )
        )

        if len(unique_points) < 2:

            raise ValueError(
                "At least two different points required!"
            )

        maximum_distance = 0.0
        farthest_pair = None

        for i in range(len(unique_points)):

            for j in range(i + 1, len(unique_points)):

                distance = dist(
                    unique_points[i],
                    unique_points[j]
                )

                if distance > maximum_distance:

                    maximum_distance = distance

                    farthest_pair = (
                        unique_points[i],
                        unique_points[j]
                    )

        if farthest_pair is None:

            raise ValueError(
                "Could not determine boundary direction!"
            )

        if maximum_distance < self.MIN_POINT_SPAN:

            raise ValueError(
                "Boundary points too close together!"
            )

        return farthest_pair

    def calculate_midpoint(self, point_a, point_b):

        return (
            (point_a[0] + point_b[0]) / 2,
            (point_a[1] + point_b[1]) / 2
        )

    def calculate_tangent(self, point_a, point_b):

        dx = point_b[0] - point_a[0]
        dy = point_b[1] - point_a[1]

        length = hypot(dx, dy)

        if length == 0:

            raise ValueError(
                "Cannot normalize zero-length vector!"
            )

        return (
            dx / length,
            dy / length
        )

    def calculate_outward_normal(
        self,
        tangent,
        midpoint,
        interior_point
    ):

        nx = -tangent[1]
        ny = tangent[0]

        inside_dx = (
            interior_point[0] - midpoint[0]
        )

        inside_dy = (
            interior_point[1] - midpoint[1]
        )

        dot_product = (
            nx * inside_dx
            + ny * inside_dy
        )

        if abs(dot_product) < 1e-6:

            raise ValueError(
                "Cannot determine normal orientation!"
            )

        if dot_product > 0:

            nx = -nx
            ny = -ny

        return (nx, ny)

    def validate_position(
        self,
        position,
        window_size
    ):

        x, y = position

        width, height = window_size

        if not (
            0 <= x < width
            and 0 <= y < height
        ):

            raise ValueError(
                "Search position outside window!"
            )

    def create_search_plan(
        self,
        original_tile,
        neighbor_tile,
        points,
        interior_point,
        window_size,
        offset=DEFAULT_SEARCH_OFFSET
    ):

        if not isfinite(offset) or offset <= 0:

            raise ValueError(
                "Search offset must be positive!"
            )

        if tuple(original_tile) == tuple(neighbor_tile):

            raise ValueError(
                "Invalid neighbor tile!"
            )

        self.validate_position(
            interior_point,
            window_size
        )

        for point in points:

            self.validate_position(
                point,
                window_size
            )

        point_a, point_b = self.find_farthest_points(
            points
        )

        midpoint = self.calculate_midpoint(
            point_a,
            point_b
        )

        tangent = self.calculate_tangent(
            point_a,
            point_b
        )

        normal = self.calculate_outward_normal(
            tangent,
            midpoint,
            interior_point
        )

        start = (
            round(midpoint[0] - normal[0] * offset),
            round(midpoint[1] - normal[1] * offset)
        )

        end = (
            round(midpoint[0] + normal[0] * offset),
            round(midpoint[1] + normal[1] * offset)
        )

        self.validate_position(
            start,
            window_size
        )

        self.validate_position(
            end,
            window_size
        )

        if start == end:

            raise ValueError(
                "Search start and end are identical!"
            )

        return {
            "original_tile": tuple(original_tile),
            "neighbor_tile": tuple(neighbor_tile),

            "point_a": point_a,
            "point_b": point_b,

            "point_span_pixels": dist(
                point_a,
                point_b
            ),

            "midpoint": midpoint,
            "tangent": tangent,
            "normal": normal,

            "interior_point": tuple(interior_point),

            "search_start": start,
            "search_end": end,

            "search_offset": offset,

            "requires_live_validation": True,
            "valid_for_live_control": False
        }

    def create_search_plans(
        self,
        accumulated_result,
        interior_point,
        offset=DEFAULT_SEARCH_OFFSET
    ):

        plans = {}
        skipped = {}

        original_tile = accumulated_result[
            "original_tile"
        ]

        window_size = accumulated_result[
            "window_size"
        ]

        if accumulated_result["unexpected_edge_count"]:

            raise ValueError(
                "Unexpected number of edge groups!"
            )

        if original_tile is None or window_size is None:

            raise ValueError(
                "No accumulated boundary data!"
            )

        for neighbor, group in (
            accumulated_result["edge_groups"].items()
        ):

            if group["enough_points"]:

                continue

            try:

                plan = self.create_search_plan(
                    original_tile=original_tile,
                    neighbor_tile=neighbor,
                    points=group["points"],
                    interior_point=interior_point,
                    window_size=window_size,
                    offset=offset
                )

                plans[neighbor] = plan

            except ValueError as error:

                skipped[neighbor] = str(error)

        return {
            "original_tile": original_tile,
            "window_size": window_size,

            "planned_edges": len(plans),
            "skipped_edges": len(skipped),

            "plans": plans,
            "skipped": skipped,

            "requires_live_validation": True,
            "valid_for_live_control": False
        }