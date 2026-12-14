import time

from game.tile_boundary import TileBoundary


def run_test():

    boundary = TileBoundary()

    inside = (1062, 519)
    outside = (1063, 519)

    expected_inside = (74.6, 115.8)
    expected_outside = (74.7, 116.1)

    rounds = 10

    passed = 0
    failed = 0

    durations = []

    print("\n========== BOUNDARY STABILITY TEST ==========")

    print("Inside position:", inside)
    print("Outside position:", outside)

    print("Expected inside:", expected_inside)
    print("Expected outside:", expected_outside)

    for round_number in range(1, rounds + 1):

        print(f"\nRound {round_number}/{rounds}")

        measurements = [
            ("Inside", inside, expected_inside),
            ("Outside", outside, expected_outside)
        ]

        for label, position, expected in measurements:

            start = time.perf_counter()

            try:

                actual = boundary.get_tile_id(
                    position[0],
                    position[1]
                )

                success = actual == expected

            except (ValueError, RuntimeError) as error:

                actual = str(error)

                success = False

            duration = time.perf_counter() - start

            durations.append(duration)

            if success:

                passed += 1
                status = "PASS"

            else:

                failed += 1
                status = "FAIL"

            print(
                f"{label}: {position} | "
                f"Expected: {expected} | "
                f"Actual: {actual} | "
                f"{status} | "
                f"{duration:.3f} s"
            )

    total = passed + failed

    print("\n========== TEST SUMMARY ==========")

    print("Total measurements:", total)
    print("Passed:", passed)
    print("Failed:", failed)

    print(
        f"Success rate: "
        f"{passed / total * 100:.2f}%"
    )

    print(
        f"Average duration: "
        f"{sum(durations) / len(durations):.3f} s"
    )

    if failed == 0:

        print("\nBoundary stability test PASSED!")

    else:

        print("\nBoundary stability test FAILED!")


if __name__ == "__main__":

    run_test()