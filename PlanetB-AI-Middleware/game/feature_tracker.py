
import cv2
import numpy as np

from game.camera_tracker import CameraTracker


class FeatureTracker:

    def __init__(self):

        self.camera = CameraTracker()

        self.orb = cv2.ORB_create(
            nfeatures=2000
        )

        self.matcher = cv2.BFMatcher(
            cv2.NORM_HAMMING,
            crossCheck=True
        )

        self.reference_keypoints = None
        self.reference_descriptors = None

    def capture_features(self):

        image = self.camera.capture_map()

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_RGB2GRAY
        )

        keypoints, descriptors = (
            self.orb.detectAndCompute(gray, None)
        )

        return keypoints, descriptors

    def set_reference(self):

        (
            self.reference_keypoints,
            self.reference_descriptors
        ) = self.capture_features()

        print(
            "Reference features:",
            len(self.reference_keypoints)
        )

    def check_camera(self):

        keypoints, descriptors = (
            self.capture_features()
        )

        if (
            descriptors is None
            or self.reference_descriptors is None
        ):

            return {
                "status": "UNKNOWN",
                "reason": "Not enough features"
            }

        matches = self.matcher.match(
            self.reference_descriptors,
            descriptors
        )

        good_matches = [
            match for match in matches
            if match.distance < 40
        ]

        if len(good_matches) < 20:

            return {
                "status": "UNKNOWN",
                "matches": len(good_matches)
            }

        distances = []

        for match in good_matches:

            reference_point = np.array(
                self.reference_keypoints[
                    match.queryIdx
                ].pt
            )

            current_point = np.array(
                keypoints[
                    match.trainIdx
                ].pt
            )

            distance = np.linalg.norm(
                current_point - reference_point
            )

            distances.append(distance)

        return {
            "status": "OK",
            "features": len(keypoints),
            "matches": len(good_matches),
            "median_movement": round(
                float(np.median(distances)), 4
            )
        }


if __name__ == "__main__":

    tracker = FeatureTracker()

    tracker.set_reference()

    input(
        "\nKeep the camera unchanged "
        "and press Enter..."
    )

    print(tracker.check_camera())

    input(
        "\nMove the camera "
        "and press Enter..."
    )

    print(tracker.check_camera())
