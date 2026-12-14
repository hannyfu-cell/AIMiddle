from math import dist


class DirectionalBoundary:

    def validate_point(self, point):

        if not isinstance(point, (tuple, list)):

            raise ValueError(
                "Point must be a tuple or list!"
            )

        if len(point) != 2:

            raise ValueError(
                "Point must contain two coordinates!"
            )

        x, y = point

        if type(x) is not int or type(y) is not int:

            raise ValueError(
                "Pixel coordinates must be integers!"
            )

        return (x, y)

    def generate_line_points(self, start, end):

        x1, y1 = self.validate_point(start)
        x2, y2 = self.validate_point(end)

        dx = abs(x2 - x1)
        dy = abs(y2 - y1)

        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1

        error = dx - dy

        points = []

        while True:

            points.append((x1, y1))

            if x1 == x2 and y1 == y2:

                break

            error2 = 2 * error

            if error2 > -dy:

                error -= dy
                x1 += sx

            if error2 < dx:

                error += dx
                y1 += sy

        return points

    def validate_line_points(
        self,
        points,
        window_size
    ):

        if not points:

            raise ValueError(
                "No line points available!"
            )

        width, height = self.validate_point(
            window_size
        )

        if width <= 0 or height <= 0:

            raise ValueError(
                "Invalid window size!"
            )

        previous_point = None
        visited = set()

        for point in points:

            x, y = self.validate_point(point)

            if not (
                0 <= x < width
                and 0 <= y < height
            ):

                raise ValueError(
                    "Line point outside window!"
                )

            if (x, y) in visited:

                raise ValueError(
                    "Duplicate line point!"
                )

            visited.add((x, y))

            if previous_point is not None:

                dx = abs(x - previous_point[0])
                dy = abs(y - previous_point[1])

                if max(dx, dy) != 1:

                    raise ValueError(
                        "Non-adjacent line points!"
                    )

            previous_point = (x, y)

        return True

    def create_line(
        self,
        start,
        end,
        window_size
    ):

        start = self.validate_point(start)
        end = self.validate_point(end)

        if start == end:

            raise ValueError(
                "Search start and end are identical!"
            )

        points = self.generate_line_points(
            start,
            end
        )

        self.validate_line_points(
            points,
            window_size
        )

        raster_length = sum(
            dist(points[i - 1], points[i])
            for i in range(1, len(points))
        )

        return {
            "start": start,
            "end": end,

            "window_size": tuple(window_size),

            "points": points,

            "point_count": len(points),

            "raster_steps": len(points) - 1,

            "direct_distance_pixels": round(
                dist(start, end),
                4
            ),

            "raster_length_pixels": round(
                raster_length,
                4
            ),

            "validated": True,

            "requires_live_validation": True,

            "valid_for_live_control": False
        }

    # ==========================================
    # ENDPOINT VALIDATION
    # ==========================================

    def validate_endpoints(
        self,
        line,
        original_tile,
        neighbor_tile,
        get_tile_id,
        rounds=3
    ):

        if type(rounds) is not int or rounds <= 0:

            raise ValueError(
                "Validation rounds must be positive integers!"
            )

        if not callable(get_tile_id):

            raise ValueError(
                "Tile reader must be callable!"
            )

        original_tile = tuple(original_tile)
        neighbor_tile = tuple(neighbor_tile)

        if original_tile == neighbor_tile:

            raise ValueError(
                "Original and neighbor tiles are identical!"
            )

        if line.get("validated") is not True:

            raise ValueError(
                "Raster line has not been validated!"
            )

        start = self.validate_point(
            line["start"]
        )

        end = self.validate_point(
            line["end"]
        )

        points = line["points"]

        self.validate_line_points(
            points,
            line["window_size"]
        )

        if start == end:

            raise ValueError(
                "Search start and end are identical!"
            )

        if (
            tuple(points[0]) != start
            or tuple(points[-1]) != end
        ):

            raise ValueError(
                "Raster line endpoints do not match!"
            )

        samples = 0

        print(
            "\n========== VALIDATING ENDPOINTS =========="
        )

        for round_index in range(rounds):

            print(
                f"\nValidation round "
                f"{round_index + 1}/{rounds}"
            )

            actual_start = get_tile_id(*start)

            samples += 1

            print(
                f"Start: {start} | "
                f"Expected: {original_tile} | "
                f"Actual: {actual_start}"
            )

            if actual_start != original_tile:

                raise RuntimeError(
                    "Search start is not inside "
                    "the original tile!"
                )

            actual_end = get_tile_id(*end)

            samples += 1

            print(
                f"End: {end} | "
                f"Expected: {neighbor_tile} | "
                f"Actual: {actual_end}"
            )

            if actual_end != neighbor_tile:

                raise RuntimeError(
                    "Search end is not inside "
                    "the expected neighbor tile!"
                )

        print(
            "\nEndpoints successfully validated!"
        )

        return {
            "start": start,
            "end": end,

            "original_tile": original_tile,
            "neighbor_tile": neighbor_tile,

            "endpoints_validated": True,

            "validation_rounds": rounds,
            "validation_samples": samples,

            "camera_verified": False,

            "requires_live_validation": True,
            "valid_for_live_control": False
        }


if __name__ == "__main__":

    boundary = DirectionalBoundary()

    original_tile = (34.3, 187.7)
    neighbor_tile = (34.3, 187.5)

    line = boundary.create_line(
        start=(954, 505),
        end=(944, 505),
        window_size=(1938, 1038)
    )

    # Simulated tile reader.
    # No interaction with the actual game.

    def simulated_tile_reader(x, y):

        if x >= 950:

            return original_tile

        return neighbor_tile

    result = boundary.validate_endpoints(
        line=line,
        original_tile=original_tile,
        neighbor_tile=neighbor_tile,
        get_tile_id=simulated_tile_reader,
        rounds=3
    )

    print(
        "\n========== ENDPOINT VALIDATION RESULT =========="
    )

    for key, value in result.items():

        print(f"{key}: {value}")