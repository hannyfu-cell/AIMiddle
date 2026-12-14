import cv2
import json
import numpy as np
from pathlib import Path


def create_hex_grid_data():
    image = cv2.imread("map_region.png")
    if image is None:
        raise FileNotFoundError("map_region.png not found!")

    height, width = image.shape[:2]

    # Exakte Werte für die rosa Felder in Ihrem Bild
    hex_w = 72
    hex_h = 84
    
    step_x = 72   # Horizontaler Abstand (volle Breite)
    step_y = 63   # Vertikaler Abstand (hex_h * 0.75)
    col_offset = 42  # Versatz für ungerade Spalten

    # Startposition des ersten Hexagons
    offset_x = 36
    offset_y = 42

    cells = []

    n_cols = int(width / step_x) + 3
    n_rows = int(height / step_y) + 3

    for col in range(-1, n_cols):
        for row in range(-1, n_rows):
            
            x = col * step_x + offset_x
            y = row * step_y + offset_y

            # Ungerade Spalten vertikal versetzen
            if col % 2:
                y += col_offset

            if not (-hex_w <= x < width + hex_w and -hex_h <= y < height + hex_h):
                continue

            # odd-q offset → axial (für flat-top)
            q = col
            r = row - (col - (col & 1)) // 2

            cells.append({
                "q": q,
                "r": r,
                "x": int(x),
                "y": int(y),
                "col": col,
                "row": row,
            })

    # Origin = Zelle nahe Bildmitte
    center_x, center_y = width / 2, height / 2
    origin = min(
        cells,
        key=lambda c: (c["x"] - center_x) ** 2 + (c["y"] - center_y) ** 2
    )

    result = image.copy()
    visible = []

    for cell in cells:
        q = cell["q"] - origin["q"]
        r = cell["r"] - origin["r"]

        visible.append({
            "q": q,
            "r": r,
            "x": cell["x"],
            "y": cell["y"],
        })

        # FLAT-TOP Hexagon-Umriss
        pts = []
        for i in range(6):
            angle = np.radians(60 * i)
            pts.append([
                int(cell["x"] + hex_w / 2 * np.cos(angle)),
                int(cell["y"] + hex_h / 2 * np.sin(angle)),
            ])
        pts = np.array(pts, dtype=np.int32)
        
        cv2.polylines(result, [pts], True, (0, 255, 0), 1)
        cv2.circle(result, (cell["x"], cell["y"]), 2, (255, 0, 0), -1)

        if q == 0 and r == 0:
            cv2.circle(result, (cell["x"], cell["y"]), 8, (0, 0, 255), 2)
            cv2.putText(result, "(0,0)", (cell["x"] + 10, cell["y"] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

    Path("hex_grid.json").write_text(
        json.dumps(visible, indent=2), encoding="utf-8"
    )
    cv2.imwrite("hex_grid_coordinates.png", result)

    print(f"Sichtbare Felder: {len(visible)}")
    print(f"Origin bei ({origin['x']}, {origin['y']})")


if __name__ == "__main__":
    create_hex_grid_data()