from game.tile_info import TileInfo
from game.geographic_camera_tracker import GeographicCameraTracker

class TileBoundary:

    def __init__(self):

        self.tile_info = TileInfo()

        self.camera_tracker = None

        self.reference_window_size = None

        self.camera_checks = 0

    def get_tile_id(self, x, y):

        # Check window before measurement
        self.validate_position(x, y)

        try:

            result = self.tile_info.get_tile_info(
                x, y
            )

        finally:

            # Check window even if recognition fails
            self.validate_position(x, y)

        return (
            result["latitude"],
            result["longitude"]
        )

    def get_window_size(self):

        return (
            self.tile_info.controller.game.width,
            self.tile_info.controller.game.height
        )

    def validate_position(self, x, y):

        width, height = self.get_window_size()

        if self.reference_window_size is not None:

            if (width, height) != self.reference_window_size:

                raise RuntimeError(
                    "Window size changed during boundary search!"
                )

        if not (
            0 <= x < width
            and 0 <= y < height
        ):

            raise ValueError(
                "Window boundary reached!"
            )

    def create_camera_reference(self):

        if self.camera_tracker is None:

            self.camera_tracker = GeographicCameraTracker()

        print("\n========== CAMERA REFERENCE ==========")

        if not self.camera_tracker.set_reference():

            raise RuntimeError(
                "Could not create camera reference!"
            )

        self.reference_window_size = (
            self.camera_tracker.reference_window_size
        )

        self.camera_checks = 0

    def verify_camera(self, stage):

        print(
            f"\n========== CAMERA CHECK: "
            f"{stage} =========="
        )

        result = self.camera_tracker.check_camera()

        self.camera_checks += 1

        print(result)

        if result["status"] != "STABLE":

            raise RuntimeError(
                f"Boundary search aborted: "
                f"Camera {result['status']} - "
                f"{result.get('reason', 'Unknown reason')}"
            )

        print("Camera stable!")

    def validate_boundary(self, result, rounds=3):

        if type(rounds) is not int or rounds <= 0:

            raise ValueError(
                "Invalid validation rounds!"
            )

        inside = result["inside"]
        outside = result["outside"]

        expected_inside = result["original_tile"]
        expected_outside = result["neighbor_tile"]

        samples = 0

        print("\n========== VALIDATING BOUNDARY ==========")

        for round_number in range(1, rounds + 1):

            print(
                f"\nValidation round "
                f"{round_number}/{rounds}"
            )

            measurements = [
                ("Inside", inside, expected_inside),
                ("Outside", outside, expected_outside)
            ]

            for label, position, expected in measurements:

                self.validate_position(*position)

                actual = self.get_tile_id(*position)

                samples += 1

                print(
                    f"{label}: {position} | "
                    f"Expected: {expected} | "
                    f"Actual: {actual}"
                )

                if actual != expected:

                    raise RuntimeError(
                        f"Boundary validation failed: "
                        f"{label} coordinate mismatch!"
                    )

        print("\nBoundary successfully validated!")

        return samples

    def refine_boundary(
        self,
        x,
        y,
        dx,
        dy,
        inside_distance,
        outside_distance,
        original_id,
        outside_id
    ):

        refinement_samples = 0

        print("\n========== REFINING BOUNDARY ==========")

        while outside_distance - inside_distance > 1:

            middle_distance = (
                inside_distance + outside_distance
            ) // 2

            middle_x = x + dx * middle_distance
            middle_y = y + dy * middle_distance

            self.validate_position(
                middle_x,
                middle_y
            )

            middle_id = self.get_tile_id(
                middle_x,
                middle_y
            )

            refinement_samples += 1

            print(
                f"Refinement: ({middle_x}, {middle_y}) "
                f"Tile: {middle_id}"
            )

            if middle_id == original_id:

                inside_distance = middle_distance

            else:

                outside_distance = middle_distance

                outside_id = middle_id

        inside = (
            x + dx * inside_distance,
            y + dy * inside_distance
        )

        outside = (
            x + dx * outside_distance,
            y + dy * outside_distance
        )

        return {
            "inside": inside,
            "outside": outside,
            "original_tile": original_id,
            "neighbor_tile": outside_id,
            "precision": (
                outside_distance - inside_distance
            ),
            "refinement_samples": refinement_samples
        }

    def find_boundary(
        self,
        x,
        y,
        dx,
        dy,
        step=5,
        max_steps=100,
        validation_rounds=3,
        check_interval=10
    ):

        if (dx, dy) not in [
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
            (1, 1),
            (1, -1),
            (-1, 1),
            (-1, -1)
        ]:

            raise ValueError(
                "Invalid search direction!"
            )

        parameters = [
            step,
            max_steps,
            validation_rounds,
            check_interval
        ]

        if any(
            type(value) is not int or value <= 0
            for value in parameters
        ):

            raise ValueError(
                "Invalid search parameters!"
            )

        return self.find_boundaries(
            x, y, {"SINGLE": (dx, dy)}, step, max_steps,
            validation_rounds, check_interval
        )["boundaries"]["SINGLE"]

    def find_boundaries(
        self, x, y, directions, step=5, max_steps=100,
        validation_rounds=3, check_interval=10
    ):
        allowed = {(1, 0), (-1, 0), (0, 1), (0, -1),
                   (1, 1), (1, -1), (-1, 1), (-1, -1)}
        if not directions or any(d not in allowed for d in directions.values()):
            raise ValueError("Invalid search directions!")
        if any(type(v) is not int or v <= 0 for v in
               (step, max_steps, validation_rounds, check_interval)):
            raise ValueError("Invalid search parameters!")

        self.reference_window_size = None
        self.camera_checks = 0
        try:
            self.create_camera_reference()
            reference_samples = len(self.camera_tracker.reference)
            original_tile = self.get_tile_id(x, y) if len(directions) > 1 else None
            boundaries = {}
            for name, (dx, dy) in directions.items():
                print(f"\n========== DIRECTION: {name} ==========")
                result = self._find_boundary(
                    x, y, dx, dy, step, max_steps,
                    validation_rounds, check_interval
                )
                if original_tile is None:
                    original_tile = result["original_tile"]
                if result["original_tile"] != original_tile:
                    raise RuntimeError("Original tile changed during search!")
                # Count the shared reference only once.
                result["camera_reference_samples"] = (
                    reference_samples if not boundaries else 0
                )
                result["total_coordinate_samples"] = (
                    result["total_samples"]
                    + result["camera_reference_samples"]
                    + result["camera_verification_samples"]
                )
                boundaries[name] = result

            return {
                "original_tile": original_tile,
                "start_position": (x, y),
                "window_size": self.reference_window_size,
                "direction_count": len(boundaries),
                "validated": True,
                "camera_verified": True,
                "boundaries": boundaries,
                "boundary_samples": sum(r["total_samples"] for r in boundaries.values()),
                "camera_reference_samples": reference_samples,
                "camera_checks": self.camera_checks,
                "camera_verification_samples": self.camera_checks * len(self.camera_tracker.points),
                "total_coordinate_samples": int(len(directions) > 1) + sum(
                    r["total_coordinate_samples"] for r in boundaries.values()
                )
            }
        finally:
            if self.camera_tracker is not None:
                self.camera_tracker.invalidate_reference()
            self.reference_window_size = None

    def _find_boundary(
        self,
        x,
        y,
        dx,
        dy,
        step,
        max_steps,
        validation_rounds,
        check_interval
    ):

        checks_before = self.camera_checks
        self.validate_position(x, y)

        original_id = self.get_tile_id(x, y)

        print("Original tile:", original_id)

        last_distance = 0

        print("\n========== COARSE SEARCH ==========")

        for i in range(1, max_steps + 1):

            distance = step * i

            next_x = x + dx * distance
            next_y = y + dy * distance

            self.validate_position(
                next_x,
                next_y
            )

            current_id = self.get_tile_id(
                next_x,
                next_y
            )

            print(
                f"Position: ({next_x}, {next_y}) "
                f"Tile: {current_id}"
            )

            if current_id != original_id:

                self.verify_camera(
                    "Before refinement"
                )

                result = self.refine_boundary(
                    x=x,
                    y=y,
                    dx=dx,
                    dy=dy,
                    inside_distance=last_distance,
                    outside_distance=distance,
                    original_id=original_id,
                    outside_id=current_id
                )

                self.verify_camera(
                    "Before validation"
                )

                validation_samples = self.validate_boundary(
                    result,
                    rounds=validation_rounds
                )

                self.verify_camera(
                    "Final verification"
                )

                result["coarse_samples"] = i

                result["validated"] = True

                result["validation_rounds"] = (
                    validation_rounds
                )

                result["validation_samples"] = (
                    validation_samples
                )

                result["total_samples"] = (
                    1
                    + i
                    + result["refinement_samples"]
                    + validation_samples
                )

                result["camera_verified"] = True

                result["camera_checks"] = (
                    self.camera_checks - checks_before
                )

                result["camera_reference_samples"] = len(
                    self.camera_tracker.reference
                )

                result["camera_verification_samples"] = (
                    result["camera_checks"]
                    * len(self.camera_tracker.points)
                )

                result["total_coordinate_samples"] = (
                    result["total_samples"]
                    + result["camera_reference_samples"]
                    + result["camera_verification_samples"]
                )

                result["window_size"] = (
                    self.reference_window_size
                )

                return result

            last_distance = distance

            if i % check_interval == 0:

                self.verify_camera(
                    f"Coarse sample {i}"
                )

        raise RuntimeError(
            "No tile boundary found!"
        )

if __name__ == "__main__":

    boundary = TileBoundary()

    boundary.tile_info.controller.activate()

    width, height = boundary.get_window_size()

    try:

        result = boundary.find_boundary(
            x=width // 2,
            y=height // 2,
            dx=1,
            dy=0,
            step=5,
            validation_rounds=3,
            check_interval=10
        )

        print("\n========== BOUNDARY RESULT ==========")

        for key, value in result.items():

            print(f"{key}: {value}")

    except (ValueError, RuntimeError) as error:

        print("\n========== BOUNDARY SEARCH FAILED ==========")

        print(error)

        raise SystemExit(1)