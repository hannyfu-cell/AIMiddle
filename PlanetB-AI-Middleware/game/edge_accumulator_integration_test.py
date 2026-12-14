from time import perf_counter

from game.multi_direction_boundary import MultiDirectionBoundary
from game.tile_contour import TileContour
from game.edge_accumulator import EdgeAccumulator
from game.geographic_camera_tracker import GeographicCameraTracker


def verify_camera(tracker):

    result = tracker.check_camera()

    print("Camera check:", result)

    if result["status"] != "STABLE":

        raise RuntimeError(
            "Camera changed during edge accumulation!"
        )


def print_summary(label, result):

    print(f"\n========== {label} ==========")

    for key, value in result.items():

        if key != "edge_groups":

            print(f"{key}: {value}")

    for neighbor, group in result["edge_groups"].items():

        print(f"\nNeighbor: {neighbor}")

        print("Points:", group["point_count"])
        print("Missing points:", group["missing_points"])
        print("Point span:", group["point_span_pixels"])
        print("Enough points:", group["enough_points"])

        for point in group["points"]:

            print("Boundary point:", point)


def main():

    detector = MultiDirectionBoundary()
    contour = TileContour()
    accumulator = EdgeAccumulator()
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

        first_grouped = contour.group_boundary_points(
            first_boundary
        )

        first_result = accumulator.add_scan(
            grouped_result=first_grouped,
            camera_reference=tracker.reference,
            camera_verified=True
        )

        print_summary(
            "FIRST ACCUMULATION RESULT",
            first_result
        )

        optimized_origin = contour.calculate_search_origin(
            first_grouped
        )

        print("\n========== OPTIMIZED SEARCH ORIGIN ==========")

        print("Original origin:", original_origin)
        print("Optimized origin:", optimized_origin)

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
                    "Optimized origin outside original tile!"
                )

        verify_camera(tracker)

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

        second_grouped = contour.group_boundary_points(
            second_boundary
        )

        accumulation_start = perf_counter()

        final_result = accumulator.add_scan(
            grouped_result=second_grouped,
            camera_reference=tracker.reference,
            camera_verified=True
        )

        accumulation_duration = (
            perf_counter() - accumulation_start
        )

        verify_camera(tracker)

        print_summary(
            "FINAL ACCUMULATION RESULT",
            final_result
        )

        print("\n========== CONSISTENCY CHECKS ==========")

        if final_result["scan_count"] != 2:

            raise RuntimeError(
                "Unexpected scan count!"
            )

        if final_result["original_tile"] != expected_tile:

            raise RuntimeError(
                "Original tile mismatch!"
            )

        if final_result["unique_points"] + (
            final_result["duplicate_points"]
        ) != final_result["total_received_points"]:

            raise RuntimeError(
                "Point statistics mismatch!"
            )

        if final_result["valid_for_live_control"]:

            raise RuntimeError(
                "Unsafe live control flag!"
            )

        print("Scan count: PASS")
        print("Original tile: PASS")
        print("Point statistics: PASS")
        print("Live control safety: PASS")

        print("\n========== ACCUMULATION SUMMARY ==========")

        print(
            "Detected edges:",
            final_result["detected_edges"]
        )

        print(
            "Unique points:",
            final_result["unique_points"]
        )

        print(
            "Duplicate points:",
            final_result["duplicate_points"]
        )

        print(
            "Ready edges:",
            final_result["ready_edges"]
        )

        print(
            "Missing points:",
            final_result["missing_points"]
        )

        print(
            "All edges detected:",
            final_result["all_edges_detected"]
        )

        print(
            "All edges have enough points:",
            final_result["all_edges_have_enough_points"]
        )

        print(
            f"Accumulation duration: "
            f"{accumulation_duration:.6f} seconds"
        )

        print(
            f"Total duration: "
            f"{perf_counter() - start_time:.4f} seconds"
        )

        print("\n========== INTEGRATION TEST COMPLETED ==========")

    except Exception:

        accumulator.reset()

        print("Accumulated data discarded!")

        raise

    finally:

        tracker.invalidate_reference()


if __name__ == "__main__":

    try:

        main()

    except (ValueError, RuntimeError) as error:

        print("\n========== INTEGRATION TEST FAILED ==========")
        print(error)

        raise SystemExit(1)