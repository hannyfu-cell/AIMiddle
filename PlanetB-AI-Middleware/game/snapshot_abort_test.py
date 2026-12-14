
import hashlib

from pathlib import Path

from game.map_scanner import MapScanner
from game.screen_snapshot import ScreenSnapshot


def calculate_hash(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


if __name__ == "__main__":

    path = Path("scanned_tiles.json")

    snapshot = ScreenSnapshot(path)

    print("\n========== SNAPSHOT ABORT TEST ==========")

    if not path.exists():

        print("Test failed: No existing snapshot!")

        raise SystemExit(1)

    print("\n1. Checking existing snapshot...")

    original = snapshot.load()

    hash_before = calculate_hash(path)

    print("Stored tiles:", original["tile_count"])

    print("Original SHA-256:", hash_before)

    print("Test: PASS")

    print("\n2. Starting map scan...")

    print(
        "Move the camera significantly "
        "after the first scan point!"
    )

    scanner = MapScanner()

    tiles = scanner.scan_region(

        start_x=919,

        start_y=469,

        end_x=1019,

        end_y=569,

        step=25,

        check_interval=10

    )

    print("\n3. Checking scan result...")

    if tiles:

        print("Test failed: Scan was not aborted!")

        raise SystemExit(1)

    print("Scan correctly aborted!")

    print("Test: PASS")

    print("\n4. Checking screen model...")

    status = scanner.get_status()

    print(status)

    if (
        status["status"] != "INVALID"
        or status["tile_count"] != 0
    ):

        print("Test: FAIL")

        raise SystemExit(1)

    print("Test: PASS")

    print("\n5. Attempting to save invalid screen data...")

    try:

        snapshot.save(scanner)

    except RuntimeError as error:

        print("Snapshot creation correctly rejected:", error)

    else:

        print("Test failed: Invalid snapshot saved!")

        raise SystemExit(1)

    print("Test: PASS")

    print("\n6. Checking existing snapshot...")

    hash_after = calculate_hash(path)

    print("Original SHA-256:", hash_before)

    print("Current SHA-256: ", hash_after)

    if hash_before != hash_after:

        print("Test failed: Snapshot was modified!")

        raise SystemExit(1)

    print("Snapshot unchanged!")

    print("Test: PASS")

    print("\n7. Loading preserved snapshot...")

    preserved = snapshot.load()

    print("Stored tiles:", preserved["tile_count"])

    print(
        "Valid for live control:",
        preserved["valid_for_live_control"]
    )

    print("Test: PASS")

    print("\nAll snapshot abort tests passed!")
