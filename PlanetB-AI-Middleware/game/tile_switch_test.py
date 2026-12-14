
import time

from game.tile_info import TileInfo


if __name__ == "__main__":

    tile_info = TileInfo()

    controller = tile_info.controller

    controller.activate()

    width = controller.game.width
    height = controller.game.height

    points = {
        "A": (int(width * 0.30), int(height * 0.30)),
        "B": (int(width * 0.70), int(height * 0.30)),
        "C": (int(width * 0.50), int(height * 0.50)),
        "D": (int(width * 0.30), int(height * 0.70)),
        "E": (int(width * 0.70), int(height * 0.70))
    }

    reference = {}

    print("\n========== REFERENCE SCAN ==========")

    # Create reference coordinates
    for name, (x, y) in points.items():

        # Allow additional time for reference readings
        controller.move_mouse(x, y)
        time.sleep(1.0)

        result = tile_info.get_tile_info(x, y)

        coordinates = (
            result["latitude"],
            result["longitude"]
        )

        reference[name] = coordinates

        print(f"Point {name}: {coordinates}")

    if len(set(reference.values())) != len(points):

        print("\nReference points are not unique!")
        print("Test aborted.")

        raise SystemExit(1)

    print("\n========== TILE SWITCH TEST ==========")

    successful = 0
    failed = 0
    durations = []

    for attempt in range(1, 6):

        print(f"\nRound {attempt}/5")

        for name, (x, y) in points.items():

            start = time.perf_counter()

            try:

                result = tile_info.get_tile_info(x, y)

                coordinates = (
                    result["latitude"],
                    result["longitude"]
                )

                if coordinates == reference[name]:

                    successful += 1
                    status = "PASS"

                else:

                    failed += 1
                    status = "FAIL"

                print(
                    f"Point {name}: "
                    f"{coordinates} | "
                    f"Expected: {reference[name]} | "
                    f"{status}"
                )

            except ValueError as error:

                failed += 1

                print(f"Point {name}: FAIL - {error}")

            durations.append(
                time.perf_counter() - start
            )

    total = successful + failed

    print("\n========== TEST RESULTS ==========")

    print("Total queries:", total)
    print("Successful:", successful)
    print("Failed:", failed)

    print(
        f"Success rate: "
        f"{successful / total * 100:.1f}%"
    )

    print(
        f"Average duration: "
        f"{sum(durations) / len(durations):.4f} seconds"
    )

    print(
        f"Fastest query: "
        f"{min(durations):.4f} seconds"
    )

    print(
        f"Slowest query: "
        f"{max(durations):.4f} seconds"
    )
