
from game.map_scanner import MapScanner


if __name__ == "__main__":

    scanner = MapScanner()

    print("\n========== SCREEN MODEL INTEGRATION TEST ==========")

    print("\n1. Creating screen model...")

    tiles = scanner.scan_region(

        start_x=944,

        start_y=494,

        end_x=994,

        end_y=544,

        step=25,

        check_interval=10

    )

    if not tiles:

        print("Test failed: Scan unsuccessful!")

        raise SystemExit(1)

    print("\n2. Checking screen model status...")

    print(scanner.get_status())

    if scanner.get_status()["status"] != "VALID":

        print("Test: FAIL")

        raise SystemExit(1)

    print("Test: PASS")

    print("\n3. Requesting valid screen data...")

    verified_tiles = scanner.get_tiles()

    print("Accessible tiles:", len(verified_tiles))

    print("Test: PASS")

    input(
        "\nMove the game camera significantly, "
        "then return to the terminal and press Enter..."
    )

    print("\n4. Requesting outdated screen data...")

    try:

        scanner.get_tiles()

    except RuntimeError as error:

        print("Data access correctly rejected:", error)

    else:

        print("Test failed: Outdated data accessible!")

        raise SystemExit(1)

    print("\n5. Checking invalidated screen model...")

    status = scanner.get_status()

    print(status)

    if (
        status["status"] != "INVALID"
        or status["tile_count"] != 0
    ):

        print("Test: FAIL")

        raise SystemExit(1)

    print("Test: PASS")

    print("\n6. Requesting invalid data again...")

    try:

        scanner.get_tiles()

    except RuntimeError as error:

        print("Data access correctly rejected:", error)

    else:

        print("Test: FAIL")

        raise SystemExit(1)

    print("Test: PASS")

    print("\nAll screen model integration tests passed!")
