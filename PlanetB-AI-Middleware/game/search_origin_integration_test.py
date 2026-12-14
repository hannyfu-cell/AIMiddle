from time import perf_counter

from game.multi_direction_boundary import MultiDirectionBoundary
from game.tile_contour import TileContour
from game.geographic_camera_tracker import GeographicCameraTracker

def print_summary(label, result):

    print(f"\n========== {label} ==========")

    print("Original tile:", result["original_tile"])
    print("Start position:", result["start_position"])
    print("Detected edges:", result["detected_edges"])
    print("Missing edges:", result["missing_edges"])

    for neighbor, group in result["edge_groups"].items():

        print(
            f"Neighbor: {neighbor} | "
            f"Points: {group['point_count']}"
        )

def verify_camera(tracker):

    result = tracker.check_camera()

    print("Camera check:", result)

    if result["status"] != "STABLE":

        raise RuntimeError(
            "Camera changed during integration test!"
        )

def main():

    detector = MultiDirectionBoundary()
    contour = TileContour()
    tracker = GeographicCameraTracker()

    controller = detector.boundary.tile_info.controller

    controller.activate()

    width, height = detector.boundary.get_window_size()

    original_origin = (
        width // 2,
        height // 2
    )

    start_time = perf_counter()

    try:

        if not tracker.set_reference():

            raise RuntimeError(
                "Could not create camera reference!"
            )

        print("\n========== FIRST BOUNDARY SEARCH ==========")

        first_boundary = detector.find_boundaries(
            x=original_origin[0],
            y=original_origin[1],
            step=5,
            max_steps=100,
            validation_rounds=3,
            check_interval=10
        )

        verify_camera(tracker)

        first_result = contour.group_boundary_points(
            first_boundary
        )

        print_summary(
            "FIRST SEARCH RESULT",
            first_result
        )

        optimized_origin = contour.calculate_search_origin(
            first_result
        )

        print("\n========== OPTIMIZED SEARCH ORIGIN ==========")

        print("Original origin:", original_origin)
        print("Optimized origin:", optimized_origin)

        print(
            "Displacement:",
            (
                optimized_origin[0] - original_origin[0],
                optimized_origin[1] - original_origin[1]
            )
        )

        expected_tile = first_result["original_tile"]

        for round_number in range(1, 4):

            actual_tile = detector.boundary.get_tile_id(
                *optimized_origin
            )

            print(
                f"Validation {round_number}/3: "
                f"{actual_tile}"
            )

            if actual_tile != expected_tile:

                raise RuntimeError(
                    "Optimized origin is outside original tile!"
                )

        verify_camera(tracker)

        print("Optimized origin successfully validated!")

        print("\n========== SECOND BOUNDARY SEARCH ==========")

        second_boundary = detector.find_boundaries(
            x=optimized_origin[0],
            y=optimized_origin[1],
            step=5,
            max_steps=100,
            validation_rounds=3,
            check_interval=10
        )

        verify_camera(tracker)

        second_result = contour.group_boundary_points(
            second_boundary
        )

        if second_result["original_tile"] != expected_tile:

            raise RuntimeError(
                "Original tile changed!"
            )

        print_summary(
            "SECOND SEARCH RESULT",
            second_result
        )

        first_neighbors = set(
            first_result["edge_groups"]
        )

        second_neighbors = set(
            second_result["edge_groups"]
        )

        combined_neighbors = (
            first_neighbors | second_neighbors
        )

        new_neighbors = (
            second_neighbors - first_neighbors
        )

        print("\n========== COMPARISON ==========")

        print("Original tile:", expected_tile)

        print(
            "First search edges:",
            len(first_neighbors)
        )

        print(
            "Second search edges:",
            len(second_neighbors)
        )

        print(
            "Combined edge groups:",
            len(combined_neighbors)
        )

        print(
            "New neighbors:",
            sorted(new_neighbors)
        )

        print(
            "All detected neighbors:",
            sorted(combined_neighbors)
        )

        print(
            "Six candidate edges detected:",
            len(combined_neighbors) == 6
        )

        print(
            f"Total duration: "
            f"{perf_counter() - start_time:.4f} seconds"
        )

        print("\n========== INTEGRATION TEST COMPLETED ==========")

    finally:

        tracker.invalidate_reference()

if __name__ == "__main__":

    try:

        main()

    except (ValueError, RuntimeError) as error:

        print("\n========== INTEGRATION TEST FAILED ==========")
        print(error)

        raise SystemExit(1)