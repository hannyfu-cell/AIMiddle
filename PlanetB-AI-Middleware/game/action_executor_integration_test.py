
from game.map_scanner import MapScanner
from game.action_executor import ActionExecutor

def test_camera_action(scanner, executor, key):

    print(f"\n========== CAMERA KEY {key.upper()} ==========")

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

        return False

    status = scanner.get_status()

    if status["status"] != "VALID":

        print("Test failed: Screen model not valid!")

        return False

    print("Initial status:", status["status"])

    print("Stored tiles:", status["tile_count"])

    print("\n2. Executing camera action...")

    result = executor.execute({

        "action": "press_key",

        "key": key

    })

    print(result)

    if not (
        result["success"]
        and result["camera_action"]
        and result["screen_model_invalidated"]
    ):

        print("Test failed: Incorrect action result!")

        return False

    print("\n3. Checking screen model...")

    status = scanner.get_status()

    print(status)

    if (
        status["status"] != "INVALID"
        or status["tile_count"] != 0
    ):

        print("Test failed: Screen model not invalidated!")

        return False

    if scanner.camera_tracker.reference is not None:

        print("Test failed: Camera reference still exists!")

        return False

    print("\n4. Requesting invalid screen data...")

    try:

        scanner.get_tiles()

    except RuntimeError as error:

        print("Data access correctly rejected:", error)

    else:

        print("Test failed: Invalid data accessible!")

        return False

    print(f"\nCamera key {key.upper()}: PASS")

    return True

if __name__ == "__main__":

    scanner = MapScanner()

    executor = ActionExecutor(
        map_scanner=scanner
    )

    print("\n========== ACTION EXECUTOR INTEGRATION TEST ==========")

    results = {}

    for key in ["w", "a", "s", "d"]:

        results[key] = test_camera_action(
            scanner,
            executor,
            key
        )

    print("\n========== TEST RESULTS ==========")

    passed = 0

    for key, success in results.items():

        status = "PASS" if success else "FAIL"

        print(f"Camera key {key.upper()}: {status}")

        if success:

            passed += 1

    print(f"\nPassed tests: {passed}/4")

    if passed == 4:

        print("\nAll camera action integration tests passed!")

    else:

        print("\nSome integration tests failed!")

        raise SystemExit(1)