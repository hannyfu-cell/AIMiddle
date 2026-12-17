
import unittest

from agents.loop_detector import LoopDetector


class LoopDetectorTests(unittest.TestCase):

    def setUp(self):

        self.detector = LoopDetector(
            max_repetitions=2,
            position_tolerance=10
        )

    @staticmethod
    def move(x=896, y=892):

        return {
            "name": "move_mouse",
            "arguments": {
                "x": x,
                "y": y
            }
        }

    @staticmethod
    def executed(decision):

        return {
            "decision": decision,
            "status": "EXECUTED",
            "executed": True
        }

    @staticmethod
    def rejected(decision):

        return {
            "decision": decision,
            "status": "REJECTED",
            "executed": False
        }

    # ======================================
    # TEST 1
    # ======================================

    def test_first_movement_allowed(self):

        self.assertTrue(
            self.detector.validate(
                self.move(),
                []
            )
        )

    # ======================================
    # TEST 2
    # ======================================

    def test_second_movement_allowed(self):

        history = [
            self.executed(self.move())
        ]

        self.assertTrue(
            self.detector.validate(
                self.move(),
                history
            )
        )

    # ======================================
    # TEST 3
    # ======================================

    def test_third_movement_rejected(self):

        history = [
            self.executed(self.move()),
            self.executed(self.move())
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Loop detected"
        ):

            self.detector.validate(
                self.move(),
                history
            )

    # ======================================
    # TEST 4
    # ======================================

    def test_small_coordinate_difference(self):

        history = [
            self.executed(self.move(896, 892)),
            self.executed(self.move(899, 894))
        ]

        with self.assertRaises(ValueError):

            self.detector.validate(
                self.move(901, 895),
                history
            )

    # ======================================
    # TEST 5
    # ======================================

    def test_different_position_allowed(self):

        history = [
            self.executed(self.move()),
            self.executed(self.move())
        ]

        self.assertTrue(
            self.detector.validate(
                self.move(811, 975),
                history
            )
        )

    # ======================================
    # TEST 6
    # ======================================

    def test_parameter_order_independent(self):

        first = self.move()

        second = {
            "name": "move_mouse",
            "arguments": {
                "y": 892,
                "x": 896
            }
        }

        self.assertTrue(
            self.detector.is_similar(
                first,
                second
            )
        )

    # ======================================
    # TEST 7
    # ======================================

    def test_rejected_action_skipped(self):

        history = [
            self.executed(self.move()),
            self.rejected(self.move(500, 500)),
            self.executed(self.move())
        ]

        with self.assertRaises(ValueError):

            self.detector.validate(
                self.move(),
                history
            )

    # ======================================
    # TEST 8
    # ======================================

    def test_other_action_breaks_sequence(self):

        click = {
            "name": "click",
            "arguments": {
                "x": 811,
                "y": 975,
                "button": "left"
            }
        }

        history = [
            self.executed(self.move()),
            self.executed(self.move()),
            self.executed(click)
        ]

        self.assertTrue(
            self.detector.validate(
                self.move(),
                history
            )
        )

    # ======================================
    # TEST 9
    # ======================================

    def test_camera_movement_allowed(self):

        decision = {
            "name": "press_key",
            "arguments": {
                "key": "w"
            }
        }

        history = [
            self.executed(decision)
            for _ in range(10)
        ]

        self.assertTrue(
            self.detector.validate(
                decision,
                history
            )
        )

    # ======================================
    # TEST 10
    # ======================================

    def test_repeated_wait_allowed(self):

        decision = {
            "name": "wait",
            "arguments": {
                "seconds": 5
            }
        }

        history = [
            self.executed(decision)
            for _ in range(10)
        ]

        self.assertTrue(
            self.detector.validate(
                decision,
                history
            )
        )

    # ======================================
    # TEST 11
    # ======================================

    def test_finish_task_allowed(self):

        history = [
            self.executed(self.move()),
            self.executed(self.move())
        ]

        decision = {
            "name": "finish_task",
            "arguments": {
                "summary": "Task completed.",
                "evidence": "Test evidence."
            }
        }

        self.assertTrue(
            self.detector.validate(
                decision,
                history
            )
        )

    # ======================================
    # TEST 12
    # ======================================

    def test_custom_repetition_limit(self):

        detector = LoopDetector(
            max_repetitions=4
        )

        history = [
            self.executed(self.move())
            for _ in range(3)
        ]

        self.assertTrue(
            detector.validate(
                self.move(),
                history
            )
        )

        history.append(
            self.executed(self.move())
        )

        with self.assertRaises(ValueError):

            detector.validate(
                self.move(),
                history
            )

    # ======================================
    # TEST 13
    # ======================================

    def test_custom_position_tolerance(self):

        detector = LoopDetector(
            position_tolerance=5
        )

        self.assertTrue(
            detector.is_similar(
                self.move(100, 100),
                self.move(103, 104)
            )
        )

        self.assertFalse(
            detector.is_similar(
                self.move(100, 100),
                self.move(104, 104)
            )
        )

    # ======================================
    # TEST 14
    # ======================================

    def test_invalid_repetition_limit(self):

        for value in [0, -1, 1.5, True, "2"]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    LoopDetector(
                        max_repetitions=value
                    )

    # ======================================
    # TEST 15
    # ======================================

    def test_invalid_position_tolerance(self):

        for value in [-1, 1.5, True, "10"]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    LoopDetector(
                        position_tolerance=value
                    )


if __name__ == "__main__":

    unittest.main()
