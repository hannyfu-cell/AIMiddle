from copy import deepcopy
from math import dist, isfinite


class EdgeAccumulator:

    EXPECTED_EDGE_COUNT = 6
    MIN_POINTS_PER_EDGE = 3

    def __init__(self):

        self.reset()

    def reset(self):

        self.original_tile = None
        self.window_size = None
        self.camera_reference = None

        self.edge_groups = {}

        self.search_origins = []

        self.scan_count = 0
        self.total_received_points = 0
        self.duplicate_points = 0

    def add_scan(
        self,
        grouped_result,
        camera_reference,
        camera_verified=False
    ):

        if camera_verified is not True:

            raise ValueError(
                "Camera reference not verified!"
            )

        if not camera_reference:

            raise ValueError(
                "Missing camera reference!"
            )

        original_tile = tuple(
            grouped_result["original_tile"]
        )

        window_size = tuple(
            grouped_result["window_size"]
        )

        start_position = tuple(
            grouped_result["start_position"]
        )

        if self.scan_count > 0:

            if original_tile != self.original_tile:

                raise ValueError(
                    "Original tile mismatch!"
                )

            if window_size != self.window_size:

                raise ValueError(
                    "Window size mismatch!"
                )

            if camera_reference != self.camera_reference:

                raise ValueError(
                    "Camera reference mismatch!"
                )

        incoming_groups = grouped_result["edge_groups"]

        if not incoming_groups:

            raise ValueError(
                "No edge groups available!"
            )

        # Work on a copy to prevent partial updates
        # if validation fails.

        updated_groups = deepcopy(
            self.edge_groups
        )

        received_points = 0
        duplicates = 0

        for neighbor, group in incoming_groups.items():

            neighbor = tuple(neighbor)

            if neighbor == original_tile:

                raise ValueError(
                    "Invalid neighbor tile!"
                )

            if neighbor not in updated_groups:

                updated_groups[neighbor] = {
                    "neighbor_tile": neighbor,
                    "points": []
                }

            target_group = updated_groups[neighbor]

            for point in group["points"]:

                point = tuple(point)

                if len(point) != 2:

                    raise ValueError(
                        "Invalid boundary point!"
                    )

                x, y = point

                if not isfinite(x) or not isfinite(y):

                    raise ValueError(
                        "Non-finite boundary point!"
                    )

                if not (
                    0 <= x < window_size[0]
                    and 0 <= y < window_size[1]
                ):

                    raise ValueError(
                        "Boundary point outside window!"
                    )

                received_points += 1

                # Reject conflicting assignments.

                for other_neighbor, other_group in (
                    updated_groups.items()
                ):

                    if other_neighbor == neighbor:
                        continue

                    if point in other_group["points"]:

                        raise ValueError(
                            "Conflicting neighbor assignment!"
                        )

                if point in target_group["points"]:

                    duplicates += 1

                else:

                    target_group["points"].append(
                        point
                    )

        if received_points == 0:

            raise ValueError(
                "No boundary points received!"
            )

        # Commit only after successful validation.

        self.original_tile = original_tile
        self.window_size = window_size

        self.camera_reference = deepcopy(
            camera_reference
        )

        self.edge_groups = updated_groups

        if start_position not in self.search_origins:

            self.search_origins.append(
                start_position
            )

        self.scan_count += 1

        self.total_received_points += received_points
        self.duplicate_points += duplicates

        return self.get_result()

    def calculate_point_span(self, points):

        maximum_distance = 0.0

        for i in range(len(points)):

            for j in range(i + 1, len(points)):

                distance = dist(
                    points[i],
                    points[j]
                )

                maximum_distance = max(
                    maximum_distance,
                    distance
                )

        return maximum_distance

    def get_result(self):

        groups = deepcopy(
            self.edge_groups
        )

        total_points = 0
        missing_points = 0
        ready_edges = 0

        for group in groups.values():

            points = group["points"]

            point_count = len(points)

            group["point_count"] = point_count

            group["missing_points"] = max(
                0,
                self.MIN_POINTS_PER_EDGE - point_count
            )

            group["point_span_pixels"] = round(
                self.calculate_point_span(points),
                4
            )

            group["enough_points"] = (
                point_count >= self.MIN_POINTS_PER_EDGE
            )

            total_points += point_count

            missing_points += group["missing_points"]

            if group["enough_points"]:

                ready_edges += 1

        detected_edges = len(groups)

        missing_edges = max(
            0,
            self.EXPECTED_EDGE_COUNT - detected_edges
        )

        missing_points += (
            missing_edges * self.MIN_POINTS_PER_EDGE
        )

        return {
            "original_tile": self.original_tile,
            "window_size": self.window_size,

            "scan_count": self.scan_count,

            "search_origins": deepcopy(
                self.search_origins
            ),

            "expected_edges": self.EXPECTED_EDGE_COUNT,
            "detected_edges": detected_edges,
            "missing_edges": missing_edges,

            "unexpected_edge_count": (
                detected_edges > self.EXPECTED_EDGE_COUNT
            ),

            "total_received_points": (
                self.total_received_points
            ),

            "unique_points": total_points,

            "duplicate_points": self.duplicate_points,

            "missing_points": missing_points,

            "ready_edges": ready_edges,

            "all_edges_detected": (
                detected_edges == self.EXPECTED_EDGE_COUNT
            ),

            "all_edges_have_enough_points": (
                detected_edges == self.EXPECTED_EDGE_COUNT
                and ready_edges == self.EXPECTED_EDGE_COUNT
            ),

            "edge_groups": groups,

            "valid_for_live_control": False
        }