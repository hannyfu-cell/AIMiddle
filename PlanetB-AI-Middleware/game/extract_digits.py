
import cv2
from pathlib import Path

def extract_digits():

    image = cv2.imread(
        "tile_info_processed.png",
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:
        raise RuntimeError("Image not found!")

    inverted = cv2.bitwise_not(image)

    contours, _ = cv2.findContours(
        inverted,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    boxes = []

    for contour in contours:

        x, y, w, h = cv2.boundingRect(contour)

        if w < 3 or h < 5:
            continue

        # Separate connected digits
        if h >= 25 and w > h * 1.05:

            split = w // 2

            boxes.append((x, y, split, h))
            boxes.append((x + split, y, w - split, h))

            print("Connected digits separated!")

        else:
            boxes.append((x, y, w, h))

    boxes.sort(key=lambda box: box[0])

    print("Characters detected:", len(boxes))

    latitude = input("Latitude: ").strip()
    longitude = input("Longitude: ").strip()

    characters = latitude + longitude

    if any(c not in "0123456789,-" for c in characters):
        print("Invalid characters!")
        return

    if len(characters) != len(boxes):
        print("Character count does not match!")
        return

    output_dir = Path("game/digit_templates")

    saved = 0

    for character, (x, y, w, h) in zip(characters, boxes):

        digit = image[y:y+h, x:x+w]

        if character == ",":
            name = "comma"

        elif character == "-":
            name = "minus"

        else:
            name = character

        folder = output_dir / name

        folder.mkdir(parents=True, exist_ok=True)

        # Find next available template number
        index = 1

        while True:

            filename = folder / f"template_{index:03d}.png"

            if not filename.exists():
                break

            index += 1

        if cv2.imwrite(str(filename), digit):

            print(f"New template saved: {filename}")

            saved += 1

        else:
            print(f"Failed to save: {filename}")

    print("\nNew templates saved:", saved)

if __name__ == "__main__":
    extract_digits()