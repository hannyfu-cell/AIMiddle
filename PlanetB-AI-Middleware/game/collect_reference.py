import json
import shutil
import re
from pathlib import Path

from game.tile_info import TileInfo


REFERENCE_DIR = Path("game/recognition_tests")


def get_next_reference_id():

    index = 1

    while True:

        reference_id = f"reference_{index:03d}"

        if not any(
            REFERENCE_DIR.glob(f"{reference_id}*")
        ):
            return reference_id

        index += 1


def collect_reference():

    REFERENCE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    tile_info = TileInfo(debug=True)

    tile_info.controller.activate()

    width = tile_info.controller.game.width
    height = tile_info.controller.game.height

    x = width // 2
    y = height // 2

    print("\n========== CAPTURING REFERENCE ==========")

    try:

        result = tile_info.get_tile_info(x, y)

        print("\nAutomatic recognition:", result)

    except ValueError as error:

        print("\nRecognition failed:", error)

        print("Manual verification is still possible.")

    print("\nOpen tile_info.png in VS Code.")
    print("Read the actual coordinates from the image.")
    print("Do not simply copy the recognition result.")

    latitude_text = input(
        "\nActual latitude: "
    ).strip().replace(".", ",")

    longitude_text = input(
        "Actual longitude: "
    ).strip().replace(".", ",")

    if not re.fullmatch(
        r"-?\d{1,2},\d",
        latitude_text
    ):
        print("Invalid latitude format!")
        return

    if not re.fullmatch(
        r"\d{1,3},\d",
        longitude_text
    ):
        print("Invalid longitude format!")
        return

    latitude = float(
        latitude_text.replace(",", ".")
    )

    longitude = float(
        longitude_text.replace(",", ".")
    )

    if not -90 <= latitude <= 90:

        print("Invalid latitude!")
        return

    if not 0 <= longitude <= 360:

        print("Invalid longitude!")
        return

    reference_id = get_next_reference_id()

    original_name = (
        f"{reference_id}_original.png"
    )

    processed_name = (
        f"{reference_id}_processed.png"
    )

    metadata_name = (
        f"{reference_id}.json"
    )

    shutil.copy2(
        "tile_info.png",
        REFERENCE_DIR / original_name
    )

    shutil.copy2(
        "tile_info_processed.png",
        REFERENCE_DIR / processed_name
    )

    metadata = {
        "id": reference_id,
        "original_image": original_name,
        "processed_image": processed_name,
        "expected_text": (
            latitude_text + longitude_text
        ),
        "latitude": latitude,
        "longitude": longitude,
        "verified_manually": True
    }

    with open(
        REFERENCE_DIR / metadata_name,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4
        )

    print("\n========== REFERENCE SAVED ==========")

    print("Reference ID:", reference_id)
    print("Latitude:", latitude)
    print("Longitude:", longitude)

    total = len(
        list(REFERENCE_DIR.glob("reference_*.json"))
    )

    print("Total references:", total)


if __name__ == "__main__":

    collect_reference()