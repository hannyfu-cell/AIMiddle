
import unittest

from unittest.mock import Mock, patch, call

from game.action_executor import ActionExecutor


class ActionExecutorTest(unittest.TestCase):

    def setUp(self):

        self.scanner = Mock()

        controller_patch = patch(
            "game.action_executor.GameController"
        )

        self.controller_class = controller_patch.start()

        self.addCleanup(controller_patch.stop)

        self.executor = ActionExecutor(
            map_scanner=self.scanner
        )

        self.controller = self.executor.controller

        self.controller.game.width = 1938

        self.controller.game.height = 1038

        self.executor.log_action = Mock()

    def test_01_camera_key_w(self):

        self.check_camera_key("w")

    def test_02_camera_key_a(self):

        self.check_camera_key("a")

    def test_03_camera_key_s(self):

        self.check_camera_key("s")

    def test_04_camera_key_d(self):

        self.check_camera_key("d")

    def check_camera_key(self, key):

        result = self.executor.execute({

            "action": "press_key",

            "key": key

        })

        self.scanner.invalidate_screen_model.assert_called_once_with(
            f"Camera movement: {key}"
        )

        self.controller.press_key.assert_called_once_with(
            key
        )

        self.assertTrue(result["success"])

        self.assertTrue(result["camera_action"])

        self.assertTrue(
            result["screen_model_invalidated"]
        )

    def test_05_uppercase_camera_key(self):

        self.check_uppercase_key("W")

    def check_uppercase_key(self, key):

        result = self.executor.execute({

            "action": "press_key",

            "key": key

        })

        self.scanner.invalidate_screen_model.assert_called_once_with(
            f"Camera movement: {key.lower()}"
        )

        self.controller.press_key.assert_called_once_with(
            key.lower()
        )

        self.assertTrue(
            result["screen_model_invalidated"]
        )

    def test_06_mouse_movement(self):

        result = self.executor.execute({

            "action": "move_mouse",

            "x": 500,

            "y": 400

        })

        self.scanner.invalidate_screen_model.assert_not_called()

        self.assertFalse(result["camera_action"])

        self.assertFalse(
            result["screen_model_invalidated"]
        )

    def test_07_non_camera_key(self):

        result = self.executor.execute({

            "action": "press_key",

            "key": "escape"

        })

        self.scanner.invalidate_screen_model.assert_not_called()

        self.assertFalse(result["camera_action"])

    def test_08_invalid_action(self):

        with self.assertRaises(ValueError):

            self.executor.execute({

                "action": "unknown"

            })

        self.scanner.invalidate_screen_model.assert_not_called()

    def test_09_invalid_mouse_button(self):

        with self.assertRaises(ValueError):

            self.executor.execute({

                "action": "click",

                "x": 500,

                "y": 400,

                "button": "invalid"

            })

        self.controller.click.assert_not_called()

    def test_10_invalidation_before_movement(self):

        sequence = Mock()

        sequence.attach_mock(
            self.scanner.invalidate_screen_model,
            "invalidate"
        )

        sequence.attach_mock(
            self.controller.press_key,
            "press_key"
        )

        self.executor.execute({

            "action": "press_key",

            "key": "w"

        })

        self.assertEqual(

            sequence.mock_calls,

            [

                call.invalidate("Camera movement: w"),

                call.press_key("w")

            ]

        )

    def test_11_camera_action_without_scanner(self):

        self.executor.map_scanner = None

        result = self.executor.execute({

            "action": "press_key",

            "key": "w"

        })

        self.assertTrue(result["camera_action"])

        self.assertFalse(
            result["screen_model_invalidated"]
        )

    def test_12_failed_invalidation_blocks_movement(self):

        self.scanner.invalidate_screen_model.side_effect = (
            RuntimeError("Invalidation failed!")
        )

        with self.assertRaises(RuntimeError):

            self.executor.execute({

                "action": "press_key",

                "key": "w"

            })

        self.controller.press_key.assert_not_called()


if __name__ == "__main__":

    unittest.main(verbosity=2)
