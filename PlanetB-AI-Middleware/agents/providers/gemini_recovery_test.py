
import unittest
import httpx2

from unittest.mock import Mock, patch

from google.genai import errors

from agents.api_recovery import APIRecovery
from agents.providers.gemini_provider import GeminiProvider
from agents.providers.gemini_context_test import GeminiContextTests


class GeminiRecoveryTests(unittest.TestCase):

    def setUp(self):

        self.provider = GeminiProvider.__new__(
            GeminiProvider
        )

        self.provider.client = Mock()

        self.recovery = APIRecovery(jitter=0)

    @staticmethod
    def create_api_error(code, message):

        error_class = (
            errors.ServerError
            if code >= 500
            else errors.ClientError
        )

        return error_class(
            code,
            {
                "error": {
                    "code": code,
                    "message": message
                }
            }
        )

    # ==========================================
    # SDK CONFIGURATION
    # ==========================================

    def test_01_sdk_retries_disabled(self):

        with patch(
            "agents.providers.gemini_provider.genai.Client"
        ) as mock_client:

            with patch(
                "agents.providers.gemini_provider.load_dotenv"
            ):

                with patch.dict(
                    "os.environ",
                    {"GEMINI_API_KEY": "test-key"}
                ):

                    provider = GeminiProvider(
                        model="test-model"
                    )

        options = mock_client.call_args.kwargs[
            "http_options"
        ]

        self.assertEqual(
            options.retry_options.attempts,
            1
        )

    def test_02_timeout_configuration_preserved(self):

        with patch(
            "agents.providers.gemini_provider.genai.Client"
        ) as mock_client:

            with patch(
                "agents.providers.gemini_provider.load_dotenv"
            ):

                with patch.dict(
                    "os.environ",
                    {"GEMINI_API_KEY": "test-key"}
                ):

                    provider = GeminiProvider(
                        model="test-model"
                    )

        options = mock_client.call_args.kwargs[
            "http_options"
        ]

        self.assertEqual(options.timeout, 120000)

    # ==========================================
    # SUCCESSFUL REQUESTS
    # ==========================================

    def test_03_successful_request(self):

        expected = Mock()

        self.provider.client.models.generate_content.return_value = (
            expected
        )

        result = self.provider.generate_content(
            model="test-model",
            contents=["Test"]
        )

        self.assertIs(result, expected)

    def test_04_arguments_preserved(self):

        arguments = {
            "model": "test-model",
            "contents": ["Test"],
            "config": Mock()
        }

        self.provider.generate_content(**arguments)

        self.provider.client.models.generate_content.assert_called_once_with(
            **arguments
        )

    # ==========================================
    # NETWORK ERROR TRANSLATION
    # ==========================================

    def test_05_timeout_translation(self):

        original = httpx2.ReadTimeout(
            "Request timed out"
        )

        self.provider.client.models.generate_content.side_effect = (
            original
        )

        with self.assertRaises(TimeoutError) as context:

            self.provider.generate_content(
                model="test-model"
            )

        self.assertIs(
            context.exception.__cause__,
            original
        )

    def test_06_connection_error_translation(self):

        original = httpx2.ConnectError(
            "Connection failed"
        )

        self.provider.client.models.generate_content.side_effect = (
            original
        )

        with self.assertRaises(ConnectionError) as context:

            self.provider.generate_content(
                model="test-model"
            )

        self.assertIs(
            context.exception.__cause__,
            original
        )

    def test_07_timeout_is_retryable(self):

        self.provider.client.models.generate_content.side_effect = (
            httpx2.ReadTimeout("Timeout")
        )

        with self.assertRaises(TimeoutError) as context:

            self.provider.generate_content(
                model="test-model"
            )

        result = self.recovery.evaluate(
            context.exception,
            retries_used=0
        )

        self.assertTrue(result["should_retry"])

        self.assertEqual(
            result["category"],
            "TIMEOUT"
        )

    def test_08_connection_error_is_retryable(self):

        self.provider.client.models.generate_content.side_effect = (
            httpx2.ConnectError("Connection failed")
        )

        with self.assertRaises(ConnectionError) as context:

            self.provider.generate_content(
                model="test-model"
            )

        result = self.recovery.evaluate(
            context.exception,
            retries_used=0
        )

        self.assertTrue(result["should_retry"])

        self.assertEqual(
            result["category"],
            "CONNECTION_ERROR"
        )

    # ==========================================
    # GEMINI API ERRORS
    # ==========================================

    def test_09_server_error_preserved(self):

        original = self.create_api_error(
            503,
            "Service unavailable"
        )

        self.provider.client.models.generate_content.side_effect = (
            original
        )

        with self.assertRaises(errors.ServerError) as context:

            self.provider.generate_content(
                model="test-model"
            )

        self.assertIs(
            context.exception,
            original
        )

    def test_10_actual_gemini_503_retryable(self):

        error = self.create_api_error(
            503,
            "Service unavailable"
        )

        result = self.recovery.evaluate(
            error,
            retries_used=0
        )

        self.assertTrue(result["should_retry"])
        self.assertEqual(result["status_code"], 503)
        self.assertEqual(result["delay_seconds"], 5)

    def test_11_actual_gemini_529_retryable(self):

        error = self.create_api_error(
            529,
            "Service overloaded"
        )

        result = self.recovery.evaluate(
            error,
            retries_used=0
        )

        self.assertTrue(result["should_retry"])
        self.assertEqual(result["status_code"], 529)

    def test_12_client_error_preserved(self):

        original = self.create_api_error(
            401,
            "Unauthorized"
        )

        self.provider.client.models.generate_content.side_effect = (
            original
        )

        with self.assertRaises(errors.ClientError) as context:

            self.provider.generate_content(
                model="test-model"
            )

        self.assertIs(
            context.exception,
            original
        )

    def test_13_authentication_error_not_retryable(self):

        error = self.create_api_error(
            401,
            "Unauthorized"
        )

        result = self.recovery.evaluate(
            error,
            retries_used=0
        )

        self.assertFalse(result["should_retry"])

    def test_14_rate_limit_retryable(self):

        error = self.create_api_error(
            429,
            "Too many requests"
        )

        result = self.recovery.evaluate(
            error,
            retries_used=0
        )

        self.assertTrue(result["should_retry"])

    def test_15_permanent_quota_not_retryable(self):

        error = self.create_api_error(
            429,
            "daily quota exceeded"
        )

        result = self.recovery.evaluate(
            error,
            retries_used=0
        )

        self.assertFalse(result["should_retry"])

        self.assertEqual(
            result["category"],
            "QUOTA_EXHAUSTED"
        )

    # ==========================================
    # NO HIDDEN RETRIES
    # ==========================================

    def test_16_provider_does_not_retry(self):

        self.provider.client.models.generate_content.side_effect = (
            self.create_api_error(
                503,
                "Service unavailable"
            )
        )

        with self.assertRaises(errors.ServerError):

            self.provider.generate_content(
                model="test-model"
            )

        self.provider.client.models.generate_content.assert_called_once()

    def test_17_unknown_error_preserved(self):

        original = ValueError(
            "Invalid configuration"
        )

        self.provider.client.models.generate_content.side_effect = (
            original
        )

        with self.assertRaises(ValueError) as context:

            self.provider.generate_content(
                model="test-model"
            )

        self.assertIs(
            context.exception,
            original
        )

        result = self.recovery.evaluate(
            context.exception,
            retries_used=0
        )

        self.assertFalse(result["should_retry"])

    # ==========================================
    # PROVIDER ENTRY POINTS
    # ==========================================

    def test_18_decide_action_uses_wrapper(self):

        fixture = GeminiContextTests()
        fixture.setUp()

        provider = fixture.provider

        with patch.object(
            provider,
            "generate_content",
            side_effect=TimeoutError("Timeout")
        ) as wrapper:

            with self.assertRaises(TimeoutError):

                provider.decide_action(
                    image=fixture.image,
                    objective="Test recovery.",
                    tools=fixture.tools,
                    memory={}
                )

        wrapper.assert_called_once()

    def test_19_analyze_image_uses_wrapper(self):

        fixture = GeminiContextTests()
        fixture.setUp()

        provider = fixture.provider

        with patch.object(
            provider,
            "generate_content",
            side_effect=TimeoutError("Timeout")
        ) as wrapper:

            with self.assertRaises(TimeoutError):

                provider.analyze_image(
                    image=fixture.image,
                    prompt="Analyze the screenshot."
                )

        wrapper.assert_called_once()

    def test_20_failed_decision_clears_old_usage(self):

        fixture = GeminiContextTests()
        fixture.setUp()

        provider = fixture.provider

        provider.last_usage = {
            "total_tokens": 999
        }

        provider.last_raw_decision = {
            "name": "move_mouse"
        }

        provider.client.models.generate_content.side_effect = (
            self.create_api_error(
                503,
                "Service unavailable"
            )
        )

        with self.assertRaises(errors.ServerError):

            provider.decide_action(
                image=fixture.image,
                objective="Test recovery.",
                tools=fixture.tools,
                memory={}
            )

        self.assertIsNone(provider.last_usage)

        self.assertIsNone(
            provider.last_raw_decision
        )


if __name__ == "__main__":

    unittest.main()
