
import unittest
import json

from types import SimpleNamespace
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime

from agents.api_recovery import APIRecovery


class MockAPIError(Exception):

    def __init__(
        self,
        status_code=None,
        message="API error",
        headers=None
    ):

        super().__init__(message)

        self.status_code = status_code
        self.headers = headers or {}


class APIRecoveryTests(unittest.TestCase):

    def setUp(self):

        self.recovery = APIRecovery(jitter=0)

    # ==========================================
    # CONFIGURATION
    # ==========================================

    def test_01_default_configuration(self):

        recovery = APIRecovery()

        self.assertEqual(
            recovery.get_config(),
            {
                "max_retries": 4,
                "initial_delay": 5,
                "backoff_factor": 2,
                "max_delay": 60,
                "jitter": 0.1
            }
        )

    def test_02_custom_configuration(self):

        recovery = APIRecovery(
            max_retries=2,
            initial_delay=3,
            backoff_factor=3,
            max_delay=30,
            jitter=0
        )

        self.assertEqual(recovery.max_retries, 2)
        self.assertEqual(recovery.calculate_delay(1), 3)
        self.assertEqual(recovery.calculate_delay(2), 9)

    def test_03_invalid_retry_limit(self):

        for value in [-1, True, 1.5, "4", None]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    APIRecovery(max_retries=value)

    def test_04_invalid_configuration(self):

        cases = [
            {"initial_delay": 0},
            {"initial_delay": -1},
            {"backoff_factor": 0.5},
            {"max_delay": 2},
            {"jitter": -0.1},
            {"jitter": 1.1},
            {"initial_delay": float("nan")},
            {"max_delay": float("inf")},
            {"initial_delay": True},
            {"backoff_factor": "2"}
        ]

        for arguments in cases:

            with self.subTest(arguments=arguments):

                with self.assertRaises(ValueError):

                    APIRecovery(**arguments)

    # ==========================================
    # STATUS CODE EXTRACTION
    # ==========================================

    def test_05_status_code_attribute(self):

        error = MockAPIError(503)

        self.assertEqual(
            self.recovery.get_status_code(error),
            503
        )

    def test_06_code_attribute(self):

        error = Exception("Service unavailable")

        error.code = 503

        self.assertEqual(
            self.recovery.get_status_code(error),
            503
        )

    def test_07_response_status_code(self):

        error = Exception("Service unavailable")

        error.response = SimpleNamespace(
            status_code=503
        )

        self.assertEqual(
            self.recovery.get_status_code(error),
            503
        )

    def test_08_string_status_code(self):

        error = MockAPIError("429")

        self.assertEqual(
            self.recovery.get_status_code(error),
            429
        )

    def test_09_invalid_status_codes(self):

        for code in [None, True, 99, 600, "invalid"]:

            with self.subTest(code=code):

                self.assertIsNone(
                    self.recovery.get_status_code(
                        MockAPIError(code)
                    )
                )

    # ==========================================
    # ERROR CLASSIFICATION
    # ==========================================

    def test_10_retryable_status_codes(self):

        for code in [408, 429, 500, 502, 503, 504]:

            with self.subTest(code=code):

                result = self.recovery.classify_error(
                    MockAPIError(code)
                )

                self.assertTrue(result["retryable"])

                self.assertEqual(
                    result["category"],
                    "TEMPORARY_API_ERROR"
                )

    def test_11_non_retryable_status_codes(self):

        for code in [400, 401, 403, 404, 405, 422]:

            with self.subTest(code=code):

                result = self.recovery.classify_error(
                    MockAPIError(code)
                )

                self.assertFalse(result["retryable"])

    def test_12_permanent_quota_errors(self):

        messages = [
            "insufficient_quota",
            "billing_hard_limit_reached",
            "daily quota exceeded",
            "monthly quota exceeded",
            "billing limit exceeded"
        ]

        for message in messages:

            with self.subTest(message=message):

                result = self.recovery.classify_error(
                    MockAPIError(429, message)
                )

                self.assertFalse(result["retryable"])

                self.assertEqual(
                    result["category"],
                    "QUOTA_EXHAUSTED"
                )

    def test_13_temporary_rate_limit(self):

        result = self.recovery.classify_error(
            MockAPIError(429, "Too many requests")
        )

        self.assertTrue(result["retryable"])

    def test_14_timeout(self):

        result = self.recovery.classify_error(
            TimeoutError("Request timed out")
        )

        self.assertTrue(result["retryable"])
        self.assertEqual(result["category"], "TIMEOUT")

    def test_15_connection_error(self):

        result = self.recovery.classify_error(
            ConnectionError("Connection lost")
        )

        self.assertTrue(result["retryable"])

        self.assertEqual(
            result["category"],
            "CONNECTION_ERROR"
        )

    def test_16_unknown_error(self):

        result = self.recovery.classify_error(
            ValueError("Invalid arguments")
        )

        self.assertFalse(result["retryable"])

        self.assertEqual(
            result["category"],
            "UNKNOWN_ERROR"
        )

    # ==========================================
    # EXPONENTIAL BACKOFF
    # ==========================================

    def test_17_exponential_backoff(self):

        delays = [
            self.recovery.calculate_delay(number)
            for number in range(1, 5)
        ]

        self.assertEqual(delays, [5, 10, 20, 40])

    def test_18_maximum_delay(self):

        self.assertEqual(
            self.recovery.calculate_delay(5),
            60
        )

        self.assertEqual(
            self.recovery.calculate_delay(100),
            60
        )

    def test_19_invalid_retry_number(self):

        for number in [0, -1, True, 1.5, "1"]:

            with self.subTest(number=number):

                with self.assertRaises(ValueError):

                    self.recovery.calculate_delay(
                        number
                    )

    def test_20_jitter_lower_bound(self):

        recovery = APIRecovery(jitter=0.1)

        with patch(
            "agents.api_recovery.random.uniform",
            return_value=-0.5
        ):

            self.assertAlmostEqual(
                recovery.calculate_delay(1),
                4.5
            )

    def test_21_jitter_upper_bound(self):

        recovery = APIRecovery(jitter=0.1)

        with patch(
            "agents.api_recovery.random.uniform",
            return_value=0.5
        ):

            self.assertAlmostEqual(
                recovery.calculate_delay(1),
                5.5
            )

    def test_22_jitter_respects_maximum(self):

        recovery = APIRecovery(jitter=0.1)

        with patch(
            "agents.api_recovery.random.uniform",
            return_value=6
        ):

            self.assertEqual(
                recovery.calculate_delay(10),
                60
            )

    # ==========================================
    # RETRY-AFTER
    # ==========================================

    def test_23_retry_after_seconds(self):

        error = MockAPIError(
            429,
            headers={"Retry-After": "30"}
        )

        self.assertEqual(
            self.recovery.get_retry_after(error),
            30
        )

    def test_24_retry_after_case_insensitive(self):

        error = MockAPIError(
            429,
            headers={"retry-after": "15"}
        )

        self.assertEqual(
            self.recovery.get_retry_after(error),
            15
        )

    def test_25_retry_after_response_headers(self):

        error = Exception("Rate limit")

        error.response = SimpleNamespace(
            status_code=429,
            headers={"Retry-After": "20"}
        )

        self.assertEqual(
            self.recovery.get_retry_after(error),
            20
        )

    def test_26_retry_after_http_date(self):

        now = datetime.now(timezone.utc)

        retry_date = now + timedelta(seconds=30)

        error = MockAPIError(
            429,
            headers={
                "Retry-After": format_datetime(
                    retry_date,
                    usegmt=True
                )
            }
        )

        with patch(
            "agents.api_recovery.datetime"
        ) as mock_datetime:

            mock_datetime.now.return_value = now

            delay = self.recovery.get_retry_after(error)

        self.assertGreaterEqual(delay, 29)
        self.assertLessEqual(delay, 30)

    def test_27_retry_after_past_date(self):

        retry_date = (
            datetime.now(timezone.utc)
            - timedelta(seconds=60)
        )

        error = MockAPIError(
            429,
            headers={
                "Retry-After": format_datetime(
                    retry_date,
                    usegmt=True
                )
            }
        )

        self.assertEqual(
            self.recovery.get_retry_after(error),
            0
        )

    def test_28_invalid_retry_after(self):

        for value in ["invalid", "-10", "NaN", "inf"]:

            with self.subTest(value=value):

                error = MockAPIError(
                    429,
                    headers={"Retry-After": value}
                )

                self.assertIsNone(
                    self.recovery.get_retry_after(error)
                )

    def test_29_retry_after_missing(self):

        self.assertIsNone(
            self.recovery.get_retry_after(
                MockAPIError(503)
            )
        )

    def test_30_retry_after_overrides_backoff(self):

        self.assertEqual(
            self.recovery.calculate_delay(
                1,
                retry_after=30
            ),
            30
        )

    def test_31_short_retry_after_preserves_backoff(self):

        self.assertEqual(
            self.recovery.calculate_delay(
                2,
                retry_after=3
            ),
            10
        )

    # ==========================================
    # RECOVERY DECISIONS
    # ==========================================

    def test_32_retry_scheduled(self):

        result = self.recovery.evaluate(
            MockAPIError(503),
            retries_used=0
        )

        self.assertTrue(result["should_retry"])

        self.assertEqual(result["retry_number"], 1)
        self.assertEqual(result["delay_seconds"], 5)

        self.assertEqual(
            result["reason"],
            "RETRY_SCHEDULED"
        )

    def test_33_retry_limit_reached(self):

        result = self.recovery.evaluate(
            MockAPIError(503),
            retries_used=4
        )

        self.assertFalse(result["should_retry"])

        self.assertEqual(
            result["reason"],
            "RETRY_LIMIT_REACHED"
        )

    def test_34_permanent_error_rejected(self):

        result = self.recovery.evaluate(
            MockAPIError(401),
            retries_used=0
        )

        self.assertFalse(result["should_retry"])

        self.assertEqual(
            result["reason"],
            "NON_RETRYABLE_ERROR"
        )

    def test_35_retry_after_exceeds_limit(self):

        error = MockAPIError(
            429,
            headers={"Retry-After": "120"}
        )

        result = self.recovery.evaluate(
            error,
            retries_used=0
        )

        self.assertFalse(result["should_retry"])

        self.assertEqual(
            result["reason"],
            "RETRY_AFTER_EXCEEDS_LIMIT"
        )

    def test_36_zero_retries(self):

        recovery = APIRecovery(max_retries=0)

        result = recovery.evaluate(
            MockAPIError(503),
            retries_used=0
        )

        self.assertFalse(result["should_retry"])

    def test_37_invalid_retry_counter(self):

        for value in [-1, True, 1.5, "0"]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.recovery.evaluate(
                        MockAPIError(503),
                        retries_used=value
                    )

    # ==========================================
    # WAIT AND SERIALIZATION
    # ==========================================

    def test_38_wait_uses_correct_delay(self):

        decision = self.recovery.evaluate(
            MockAPIError(503),
            retries_used=0
        )

        with patch(
            "agents.api_recovery.time.sleep"
        ) as mock_sleep:

            self.recovery.wait(decision)

            mock_sleep.assert_called_once_with(5)

    def test_39_wait_rejected_decision(self):

        decision = self.recovery.evaluate(
            MockAPIError(401),
            retries_used=0
        )

        with patch(
            "agents.api_recovery.time.sleep"
        ) as mock_sleep:

            with self.assertRaises(ValueError):

                self.recovery.wait(decision)

            mock_sleep.assert_not_called()

    def test_40_result_json_serializable(self):

        decision = self.recovery.evaluate(
            MockAPIError(503),
            retries_used=0
        )

        serialized = json.dumps(
            decision,
            allow_nan=False
        )

        self.assertEqual(
            json.loads(serialized),
            decision
        )


if __name__ == "__main__":

    unittest.main()
