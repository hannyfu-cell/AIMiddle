from time import perf_counter

from game.multi_direction_boundary import MultiDirectionBoundary
from game.tile_contour import TileContour


def main():

    detector = MultiDirectionBoundary()
    contour = TileContour()

    detector.boundary.tile_info.controller.activate()

    width, height = detector.boundary.get_window_size()

    x = width // 2
    y = height // 2

    print("\n========== TILE CONTOUR INTEGRATION TEST ==========")

    print("Start position:", (x, y))
    print("Window size:", (width, height))

    start_time = perf_counter()

    boundary_result = detector.find_boundaries(
        x=x,
        y=y,
        step=5,
        max_steps=100,
        validation_rounds=3,
        check_interval=10
    )

    boundary_duration = perf_counter() - start_time

    grouping_start = perf_counter()

    result = contour.group_boundary_points(
        boundary_result
    )

    grouping_duration = perf_counter() - grouping_start

    print("\n========== EDGE GROUPING RESULT ==========")

    for key, value in result.items():

        if key != "edge_groups":

            print(f"{key}: {value}")

    for index, (neighbor, group) in enumerate(
        result["edge_groups"].items(),
        start=1
    ):

        print(f"\n========== EDGE GROUP {index} ==========")

        print("Neighbor tile:", neighbor)
        print("Point count:", group["point_count"])
        print("Directions:", group["directions"])
        print("Enough points:", group["enough_points"])

        for point in group["points"]:

            print("Boundary point:", point)

    total_points = sum(
        group["point_count"]
        for group in result["edge_groups"].values()
    )

    ready_edges = sum(
        group["enough_points"]
        for group in result["edge_groups"].values()
    )

    print("\n========== CONTOUR SUMMARY ==========")

    print("Original tile:", result["original_tile"])
    print("Expected edges:", result["expected_edges"])
    print("Detected edge groups:", result["detected_edges"])
    print("Missing edges:", result["missing_edges"])
    print("Total boundary points:", total_points)
    print("Groups with enough points:", ready_edges)

    print(
        "Total coordinate samples:",
        boundary_result["total_coordinate_samples"]
    )

    print(
        f"Boundary search duration: "
        f"{boundary_duration:.4f} seconds"
    )

    print(
        f"Grouping duration: "
        f"{grouping_duration:.6f} seconds"
    )

    print(
        f"Total duration: "
        f"{perf_counter() - start_time:.4f} seconds"
    )

    print("\n========== INTEGRATION TEST COMPLETED ==========")


if __name__ == "__main__":

    try:

        main()

    except (ValueError, RuntimeError) as error:

        print("\n========== INTEGRATION TEST FAILED ==========")
        print(error)

        raise SystemExit(1)