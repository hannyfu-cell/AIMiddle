import json
import time
import cv2

from pathlib import Path
from collections import Counter
from difflib import SequenceMatcher

from game.digit_recognition import DigitRecognition


REFERENCE_DIR = Path("game/recognition_tests")

EXPECTED_REFERENCES = 15


def percentage(value, total):

    if total == 0:
        return 0.0

    return value / total * 100


def print_confusion_matrix(confusion):

    digits = "0123456789"

    print("\n========== CONFUSION MATRIX ==========")

    print("Rows: Expected digit")
    print("Columns: Recognized digit")

    print()

    print(
        f"{'':>8}" +
        "".join(f"{digit:>5}" for digit in digits) +
        f"{'Other':>7}"
    )

    for expected in digits:

        row = f"{expected:>8}"

        for recognized in digits:

            count = confusion[
                (expected, recognized)
            ]

            row += f"{count:>5}"

        other = sum(
            count
            for (exp, rec), count in confusion.items()
            if exp == expected and rec not in digits
        )

        row += f"{other:>7}"

        print(row)


def compare_characters(expected, recognized, confusion):

    correct = 0
    substitutions = 0
    deletions = 0
    insertions = 0

    matcher = SequenceMatcher(
        None,
        expected,
        recognized,
        autojunk=False
    )

    for operation, i1, i2, j1, j2 in matcher.get_opcodes():

        expected_part = expected[i1:i2]
        recognized_part = recognized[j1:j2]

        if operation == "equal":

            correct += len(expected_part)

            for character in expected_part:

                confusion[
                    (character, character)
                ] += 1

        elif operation == "replace":

            paired = min(
                len(expected_part),
                len(recognized_part)
            )

            for index in range(paired):

                confusion[
                    (
                        expected_part[index],
                        recognized_part[index]
                    )
                ] += 1

                substitutions += 1

            for character in expected_part[paired:]:

                confusion[(character, "<missing>")] += 1

                deletions += 1

            insertions += len(
                recognized_part[paired:]
            )

        elif operation == "delete":

            for character in expected_part:

                confusion[(character, "<missing>")] += 1

                deletions += 1

        elif operation == "insert":

            insertions += len(recognized_part)

    return {
        "correct": correct,
        "substitutions": substitutions,
        "deletions": deletions,
        "insertions": insertions
    }


def run_test():

    recognition = DigitRecognition(debug=False)

    reference_files = sorted(
        REFERENCE_DIR.glob("reference_*.json")
    )

    if len(reference_files) != EXPECTED_REFERENCES:

        raise RuntimeError(
            f"Expected {EXPECTED_REFERENCES} references, "
            f"found {len(reference_files)}"
        )

    confusion = Counter()

    total_references = 0
    correct_references = 0
    correct_coordinates = 0

    total_characters = 0
    correct_characters = 0

    substitutions = 0
    deletions = 0
    insertions = 0

    uncertain_characters = 0
    rejected_characters = 0

    all_scores = []
    all_margins = []
    all_durations = []

    errors = []

    print("\n========== ACCURACY TEST ==========")

    for reference_file in reference_files:

        with open(
            reference_file,
            "r",
            encoding="utf-8"
        ) as file:

            reference = json.load(file)

        if not reference.get("verified_manually"):

            raise RuntimeError(
                f"Reference not verified: {reference_file}"
            )

        reference_id = reference["id"]

        expected = reference["expected_text"]

        image_path = (
            REFERENCE_DIR /
            reference["processed_image"]
        )

        image = cv2.imread(
            str(image_path),
            cv2.IMREAD_GRAYSCALE
        )

        if image is None:

            raise RuntimeError(
                f"Image not found: {image_path}"
            )

        start = time.perf_counter()

        recognized = recognition.recognize_image(
            image
        )

        duration = time.perf_counter() - start

        all_durations.append(duration)

        total_references += 1
        total_characters += len(expected)

        comparison = compare_characters(
            expected,
            recognized,
            confusion
        )

        correct_characters += comparison["correct"]

        substitutions += comparison["substitutions"]
        deletions += comparison["deletions"]
        insertions += comparison["insertions"]

        text_correct = expected == recognized

        if text_correct:

            correct_references += 1

        try:

            coordinates = recognition.parse_coordinates(
                recognized
            )

            coordinates_correct = (
                coordinates["latitude"]
                == reference["latitude"]
                and
                coordinates["longitude"]
                == reference["longitude"]
            )

        except ValueError:

            coordinates_correct = False

        if coordinates_correct:

            correct_coordinates += 1

        summary = recognition.last_summary

        uncertain_characters += summary["uncertain"]
        rejected_characters += summary["rejected"]

        for diagnostic in recognition.last_diagnostics:

            all_scores.append(
                diagnostic["score"]
            )

            if diagnostic["margin"] is not None:

                all_margins.append(
                    diagnostic["margin"]
                )

        passed = (
            text_correct and coordinates_correct
        )

        status = "PASS" if passed else "FAIL"

        print(f"\n{reference_id}: {status}")

        print("Expected:  ", expected)
        print("Recognized:", recognized)

        print(
            "Uncertain:",
            summary["uncertain"]
        )

        print(
            "Rejected:",
            summary["rejected"]
        )

        print(f"Duration: {duration:.4f} s")

        if not passed:

            errors.append({
                "id": reference_id,
                "expected": expected,
                "recognized": recognized,
                "diagnostics": recognition.last_diagnostics
            })

    print("\n========== TEST SUMMARY ==========")

    print("References:", total_references)

    print(
        "Correct reference texts:",
        f"{correct_references}/{total_references}"
    )

    print(
        "Correct coordinate pairs:",
        f"{correct_coordinates}/{total_references}"
    )

    print(
        "Coordinate accuracy:",
        f"{percentage(correct_coordinates, total_references):.2f}%"
    )

    print(
        "Correct aligned characters:",
        f"{correct_characters}/{total_characters}"
    )

    print(
        "Aligned character accuracy:",
        f"{percentage(correct_characters, total_characters):.2f}%"
    )

    print("Substitutions:", substitutions)
    print("Deletions:", deletions)
    print("Insertions:", insertions)

    print("Uncertain characters:", uncertain_characters)
    print("Rejected characters:", rejected_characters)

    if all_scores:

        print(
            "Average score:",
            f"{sum(all_scores) / len(all_scores):.3f}"
        )

        print(
            "Minimum score:",
            f"{min(all_scores):.3f}"
        )

    if all_margins:

        print(
            "Average margin:",
            f"{sum(all_margins) / len(all_margins):.3f}"
        )

        print(
            "Minimum margin:",
            f"{min(all_margins):.3f}"
        )

    if all_durations:

        print(
            "Average recognition duration:",
            f"{sum(all_durations) / len(all_durations):.4f} s"
        )

        print(
            "Total recognition duration:",
            f"{sum(all_durations):.4f} s"
        )

    print_confusion_matrix(confusion)

    print("\n========== CHARACTER ERRORS ==========")

    found_errors = False

    for (expected, recognized), count in sorted(
        confusion.items()
    ):

        if expected != recognized:

            found_errors = True

            print(
                f"{expected} -> {recognized}: "
                f"{count} occurrence(s)"
            )

    if not found_errors and insertions == 0:

        print("No character errors detected.")

    if insertions:

        print("Additional characters:", insertions)

    print("\n========== FAILED REFERENCES ==========")

    if not errors:

        print("No failed references.")

    else:

        for error in errors:

            print("\nReference:", error["id"])

            print("Expected:  ", error["expected"])
            print("Recognized:", error["recognized"])

            for diagnostic in error["diagnostics"]:

                recognition.print_diagnostic(
                    diagnostic
                )

    print("\n========== TEST COMPLETED ==========")


if __name__ == "__main__":

    run_test()