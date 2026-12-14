class TileContour:

    EXPECTED_EDGE_COUNT = 6
    MIN_POINTS_PER_EDGE = 3

    def group_boundary_points(self, boundary_result):

        if not boundary_result.get("validated"):
            raise ValueError(
                "Boundary result is not validated!"
            )

        if not boundary_result.get("camera_verified"):
            raise ValueError(
                "Camera reference is not verified!"
            )

        original_tile = tuple(
            boundary_result["original_tile"]
        )

        edge_groups = {}

        for direction, boundary in (
            boundary_result["boundaries"].items()
        ):

            if not boundary.get("validated"):
                raise ValueError(
                    f"Invalid boundary: {direction}"
                )

            if not boundary.get("camera_verified"):
                raise ValueError(
                    f"Camera not verified: {direction}"
                )

            if tuple(boundary["original_tile"]) != original_tile:
                raise ValueError(
                    "Original tile mismatch!"
                )

            if boundary["precision"] != 1:
                raise ValueError(
                    "Invalid boundary precision!"
                )

            neighbor = tuple(
                boundary["neighbor_tile"]
            )

            if neighbor == original_tile:
                raise ValueError(
                    "Invalid neighbor tile!"
                )

            inside = boundary["inside"]
            outside = boundary["outside"]

            midpoint = (
                (inside[0] + outside[0]) / 2,
                (inside[1] + outside[1]) / 2
            )

            if neighbor not in edge_groups:

                edge_groups[neighbor] = {
                    "neighbor_tile": neighbor,
                    "points": [],
                    "directions": []
                }

            group = edge_groups[neighbor]

            if midpoint not in group["points"]:
                group["points"].append(midpoint)

            group["directions"].append(direction)

        for group in edge_groups.values():

            group["point_count"] = len(
                group["points"]
            )

            group["enough_points"] = (
                group["point_count"]
                >= self.MIN_POINTS_PER_EDGE
            )

        detected_edges = len(edge_groups)

        return {
            "original_tile": original_tile,
            "start_position": boundary_result[
                "start_position"
            ],
            "window_size": boundary_result[
                "window_size"
            ],
            "expected_edges": self.EXPECTED_EDGE_COUNT,
            "detected_edges": detected_edges,
            "missing_edges": max(
                0,
                self.EXPECTED_EDGE_COUNT - detected_edges
            ),
            "unexpected_edge_count": (
                detected_edges > self.EXPECTED_EDGE_COUNT
            ),
            "edge_groups": edge_groups,
            "all_edges_detected": (
                detected_edges == self.EXPECTED_EDGE_COUNT
            ),
            "valid_for_live_control": False
        }
    
    def calculate_search_origin(self, grouped_result):

        points = []

        for group in grouped_result["edge_groups"].values():

            points.extend(group["points"])

        if not points:

            raise ValueError(
                "No boundary points available!"
            )

        mean_x = sum(
            point[0] for point in points
        ) / len(points)

        mean_y = sum(
            point[1] for point in points
        ) / len(points)

        return (
            round(mean_x),
            round(mean_y)
        )