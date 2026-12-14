import cv2
import numpy as np
from pathlib import Path
import re


class DigitRecognition:

    MIN_SCORE = 0.65

    WARNING_SCORE = 0.85
    WARNING_MARGIN = 0.10

    def __init__(self, debug=False):

        self.debug = debug

        self.templates = {}

        self.last_diagnostics = []
        self.last_summary = {}

        self.load_templates()

    def normalize(self, image):

        height, width = image.shape

        scale = min(
            32 / width,
            48 / height
        )

        new_width = max(1, round(width * scale))
        new_height = max(1, round(height * scale))

        resized = cv2.resize(
            image,
            (new_width, new_height),
            interpolation=cv2.INTER_NEAREST
        )

        canvas = np.full(
            (56, 40),
            255,
            dtype=np.uint8
        )

        x = (40 - new_width) // 2
        y = (56 - new_height) // 2

        canvas[
            y:y + new_height,
            x:x + new_width
        ] = resized

        return canvas

    def load_templates(self):

        directory = Path("game/digit_templates")

        total_templates = 0

        for folder in sorted(directory.iterdir()):

            if not folder.is_dir():
                continue

            character = folder.name

            if character == "comma":
                character = ","

            elif character == "minus":
                character = "-"

            if character not in "0123456789,-":
                continue

            self.templates[character] = []

            for file in sorted(folder.glob("*.png")):

                image = cv2.imread(
                    str(file),
                    cv2.IMREAD_GRAYSCALE
                )

                if image is None:
                    continue

                normalized = self.normalize(image)

                self.templates[character].append(
                    normalized
                )

                total_templates += 1

            print(
                f"Character {character}: "
                f"{len(self.templates[character])} templates"
            )

        print("Characters loaded:", len(self.templates))
        print("Templates loaded:", total_templates)

    def recognize_digit_detailed(self, image):

        normalized = self.normalize(image)

        character_scores = {}

        for character, templates in self.templates.items():

            best_score = -1.0

            for template in templates:

                result = cv2.matchTemplate(
                    normalized,
                    template,
                    cv2.TM_CCOEFF_NORMED
                )

                score = float(result[0, 0])

                if score > best_score:

                    best_score = score

            if templates:

                character_scores[character] = best_score

        ranking = sorted(
            character_scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        if not ranking:

            return {
                "character": None,
                "score": -1.0,
                "alternative": None,
                "alternative_score": None,
                "margin": None,
                "status": "REJECTED",
                "warnings": ["No templates available"]
            }

        best_character, best_score = ranking[0]

        alternative = None
        alternative_score = None
        margin = None

        if len(ranking) >= 2:

            alternative, alternative_score = ranking[1]

            margin = best_score - alternative_score

        warnings = []

        if best_score < self.WARNING_SCORE:

            warnings.append("Low score")

        if margin is None:

            warnings.append("No alternative available")

        elif margin < self.WARNING_MARGIN:

            warnings.append("Small margin")

        if best_score < self.MIN_SCORE:

            status = "REJECTED"

        elif warnings:

            status = "UNCERTAIN"

        else:

            status = "OK"

        return {
            "character": best_character,
            "score": best_score,
            "alternative": alternative,
            "alternative_score": alternative_score,
            "margin": margin,
            "status": status,
            "warnings": warnings
        }

    def recognize_digit(self, image):

        # Preserve the existing interface
        result = self.recognize_digit_detailed(image)

        return result["character"], result["score"]

    def print_diagnostic(self, diagnostic):

        character = diagnostic["character"]
        score = diagnostic["score"]

        alternative = diagnostic["alternative"]
        alternative_score = diagnostic["alternative_score"]

        margin = diagnostic["margin"]
        status = diagnostic["status"]

        alternative_text = (
            f"{alternative} ({alternative_score:.3f})"
            if alternative_score is not None
            else "N/A"
        )

        margin_text = (
            f"{margin:.3f}"
            if margin is not None
            else "N/A"
        )

        print(
            f"Character: {character} | "
            f"Score: {score:.3f} | "
            f"Alternative: {alternative_text} | "
            f"Margin: {margin_text} | "
            f"Status: {status}"
        )

        for warning in diagnostic["warnings"]:

            print("  Warning:", warning)

    def create_summary(self):

        diagnostics = self.last_diagnostics

        scores = [
            item["score"]
            for item in diagnostics
        ]

        margins = [
            item["margin"]
            for item in diagnostics
            if item["margin"] is not None
        ]

        uncertain = sum(
            item["status"] == "UNCERTAIN"
            for item in diagnostics
        )

        rejected = sum(
            item["status"] == "REJECTED"
            for item in diagnostics
        )

        accepted = sum(
            item["status"] == "OK"
            for item in diagnostics
        )

        self.last_summary = {
            "characters": len(diagnostics),
            "accepted": accepted,
            "uncertain": uncertain,
            "rejected": rejected,
            "average_score": (
                sum(scores) / len(scores)
                if scores else None
            ),
            "minimum_score": (
                min(scores)
                if scores else None
            ),
            "average_margin": (
                sum(margins) / len(margins)
                if margins else None
            ),
            "minimum_margin": (
                min(margins)
                if margins else None
            )
        }

        return self.last_summary

    def print_summary(self):

        summary = self.last_summary

        print("\n========== RECOGNITION SUMMARY ==========")

        print("Characters:", summary["characters"])
        print("Accepted:", summary["accepted"])
        print("Uncertain:", summary["uncertain"])
        print("Rejected:", summary["rejected"])

        for key in [
            "average_score",
            "minimum_score",
            "average_margin",
            "minimum_margin"
        ]:

            value = summary[key]

            label = key.replace("_", " ").capitalize()

            if value is None:

                print(f"{label}: N/A")

            else:

                print(f"{label}: {value:.3f}")

        print("=========================================")

    def recognize_image(self, image):

        self.last_diagnostics = []
        self.last_summary = {}

        inverted = cv2.bitwise_not(image)

        contours, _ = cv2.findContours(
            inverted,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        boxes = []

        for contour in contours:

            x, y, w, h = cv2.boundingRect(contour)

            # Ignore small artifacts
            if w < 3 or h < 5:
                continue

            # Separate connected digits
            if h >= 25 and w > h * 1.05:

                split = w // 2

                boxes.append((
                    x,
                    y,
                    split,
                    h
                ))

                boxes.append((
                    x + split,
                    y,
                    w - split,
                    h
                ))

                if self.debug:
                    print("Connected digits separated!")

            else:

                boxes.append((x, y, w, h))

        # Sort characters from left to right
        boxes.sort(key=lambda box: box[0])

        result = ""

        for index, (x, y, w, h) in enumerate(boxes):

            digit = image[y:y+h, x:x+w]

            diagnostic = self.recognize_digit_detailed(
                digit
            )

            diagnostic["index"] = index

            diagnostic["bounding_box"] = {
                "x": x,
                "y": y,
                "width": w,
                "height": h
            }

            self.last_diagnostics.append(diagnostic)

            if self.debug:

                self.print_diagnostic(diagnostic)

            character = diagnostic["character"]
            score = diagnostic["score"]

            # Preserve the existing acceptance logic
            if character is None or score < self.MIN_SCORE:

                result += "?"

            else:

                result += character

        self.create_summary()

        if self.debug:

            self.print_summary()

        return result

    def parse_coordinates(self, text):

        pattern = r"(-?\d{1,2},\d)(-?\d{1,3},\d)"

        match = re.fullmatch(pattern, text)

        if match is None:

            raise ValueError(
                f"Invalid coordinates: {text}"
            )

        latitude = float(
            match.group(1).replace(",", ".")
        )

        longitude = float(
            match.group(2).replace(",", ".")
        )

        if not -90 <= latitude <= 90:

            raise ValueError("Invalid latitude!")

        if not 0 <= longitude <= 360:

            raise ValueError("Invalid longitude!")

        return {
            "latitude": latitude,
            "longitude": longitude
        }


if __name__ == "__main__":

    recognition = DigitRecognition(debug=True)

    image = cv2.imread(
        "tile_info_processed.png",
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:

        raise RuntimeError("Image not found!")

    result = recognition.recognize_image(image)

    print("Recognition result:", result)

    try:

        coordinates = recognition.parse_coordinates(result)

        print("Coordinates:", coordinates)

    except ValueError as error:

        print("Recognition failed:", error)