
import cv2


def detect_hexagons():

    image = cv2.imread("map_region.png")
    edges = cv2.imread("map_edges.png", cv2.IMREAD_GRAYSCALE)

    if image is None or edges is None:
        raise FileNotFoundError("Required images not found!")

    contours, _ = cv2.findContours(
        edges,
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_SIMPLE
    )

    result = image.copy()
    detected = 0

    for contour in contours:

        area = cv2.contourArea(contour)

        # Ignore very small and very large contours
        if area < 150 or area > 3000:
            continue

        perimeter = cv2.arcLength(contour, True)

        approx = cv2.approxPolyDP(
            contour,
            0.04 * perimeter,
            True
        )

        # Allow approximately five to seven corners
        if not (5 <= len(approx) <= 7):
            continue

        x, y, w, h = cv2.boundingRect(approx)

        # Filter by approximate dimensions
        if not (15 <= w <= 80 and 15 <= h <= 80):
            continue

        # Draw candidate
        cv2.polylines(
            result,
            [approx],
            True,
            (0, 255, 0),
            2
        )

        detected += 1

    cv2.imwrite("map_hex_candidates.png", result)

    print("Hexagon candidates detected:", detected)
    print("Saved: map_hex_candidates.png")


if __name__ == "__main__":
    detect_hexagons()
