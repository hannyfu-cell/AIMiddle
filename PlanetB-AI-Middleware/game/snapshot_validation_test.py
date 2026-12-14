
from game.screen_snapshot import ScreenSnapshot


if __name__ == "__main__":

    snapshot = ScreenSnapshot()

    print("\n========== SNAPSHOT VALIDATION ==========")

    data = snapshot.load()

    print("\nSchema version:", data["schema_version"])

    print("Data type:", data["data_type"])

    print(
        "Valid for live control:",
        data["valid_for_live_control"]
    )

    print("Created at:", data["created_at"])

    print("Saved at:", data["saved_at"])

    print("Window size:", data["window_size"])

    print("Stored tiles:", data["tile_count"])

    print("\n========== CAMERA REFERENCE ==========")

    for index, coordinates in data["camera_reference"].items():

        print(f"Point {index}: {coordinates}")

    print("\n========== TILE DATA ==========")

    tiles = data["tiles"]

    width, height = data["window_size"]

    total_points = 0

    for tile_id, tile in tiles.items():

        points = tile["screen_points"]

        print(
            f"Tile {tile_id}: "
            f"{len(points)} screen points"
        )

        expected_id = (
            f"{tile['latitude']:.1f},"
            f"{tile['longitude']:.1f}"
        )

        if tile_id != expected_id:

            raise ValueError("Invalid tile ID!")

        if not points:

            raise ValueError("Tile has no screen points!")

        for point in points:

            x = point["x"]

            y = point["y"]

            if not (
                0 <= x < width
                and 0 <= y < height
            ):

                raise ValueError(
                    "Screen point outside window!"
                )

        total_points += len(points)

    print("\n========== VALIDATION RESULTS ==========")

    if data["tile_count"] != len(tiles):

        raise ValueError("Incorrect tile count!")

    if len(data["camera_reference"]) != 5:

        raise ValueError("Incomplete camera reference!")

    if data["valid_for_live_control"] is not False:

        raise ValueError("Unsafe snapshot!")

    print("Tile count: PASS")

    print("Tile IDs: PASS")

    print("Screen point bounds: PASS")

    print("Camera reference: PASS")

    print("Live control protection flag: PASS")

    print("\nTotal tiles:", len(tiles))

    print("Total screen points:", total_points)

    print("\nSnapshot validation successful!")
