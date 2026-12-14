import json
import math
from pathlib import Path

def calibrate():
    print("=== Planet B Hex-Grid Kalibrierung ===")
    print("Bitte geben Sie die Pixel-Koordinaten von DREI Hexagon-Zentren ein.")
    print("Kommazahlen (z.B. 412.5) sind erlaubt und erwünscht!\n")

    try:
        x1 = float(input("Punkt 1 (X): "))
        y1 = float(input("Punkt 1 (Y): "))
        x2 = float(input("Punkt 2 (X): "))
        y2 = float(input("Punkt 2 (Y): "))
        x3 = float(input("Punkt 3 (X): "))
        y3 = float(input("Punkt 3 (Y): "))
    except ValueError:
        print("Fehler: Bitte nur Zahlen eingeben (z.B. 412.5).")
        return

    # Vektoren zwischen den Punkten berechnen
    dx1 = x2 - x1
    dy1 = y2 - y1
    dx2 = x3 - x1
    dy2 = y3 - y1

    len1 = math.sqrt(dx1**2 + dy1**2)
    len2 = math.sqrt(dx2**2 + dy2**2)

    print(f"\nAbstand P1-P2: {len1:.2f} px")
    print(f"Abstand P1-P3: {len2:.2f} px")

    dot = dx1*dx2 + dy1*dy2
    # Schutz vor Division durch Null, falls Punkte auf einer Linie liegen
    if len1 * len2 == 0:
        print("Fehler: Punkte dürfen nicht identisch sein.")
        return
        
    angle = math.degrees(math.acos(max(-1.0, min(1.0, dot / (len1 * len2)))))
    print(f"Winkel zwischen den Vektoren: {angle:.2f}°")

    grid_data = {
        "p1": {"x": x1, "y": y1},
        "p2": {"x": x2, "y": y2},
        "p3": {"x": x3, "y": y3},
        "vector_x": {"dx": dx1, "dy": dy1},
        "vector_y": {"dx": dx2, "dy": dy2}
    }

    Path("grid_calibration.json").write_text(
        json.dumps(grid_data, indent=4), encoding="utf-8"
    )
    print("\nKalibrierung erfolgreich gespeichert in 'grid_calibration.json'.")
    print("Sie können jetzt 'python -m game.hex_grid_data' ausführen.")

if __name__ == "__main__":
    calibrate()