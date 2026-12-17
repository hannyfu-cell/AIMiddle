
import math
import random
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


class APIRecovery:

    RETRYABLE_STATUS_CODES = {
      408,
      429,
      500,
      502,
      503,
      504,
      529
    }
    PERMANENT_QUOTA_MARKERS = (
        "insufficient_quota",
        "billing_hard_limit_reached",
        "daily quota exceeded",
        "monthly quota exceeded",
        "billing limit exceeded"
    )

    def __init__(
        self,
        max_retries=4,
        initial_delay=5,
        backoff_factor=2,
        max_delay=60,
        jitter=0.1
    ):

        if type(max_retries) is not int or max_retries < 0:
            raise ValueError("Invalid retry limit!")

        values = {
            "initial_delay": initial_delay,
            "backoff_factor": backoff_factor,
            "max_delay": max_delay,
            "jitter": jitter
        }

        for name, value in values.items():

            if (
                type(value) not in (int, float)
                or not math.isfinite(value)
            ):
                raise ValueError(
                    f"Invalid recovery parameter: {name}"
                )

        if initial_delay <= 0:
            raise ValueError("Invalid initial delay!")

        if backoff_factor < 1:
            raise ValueError("Invalid backoff factor!")

        if max_delay < initial_delay:
            raise ValueError("Invalid maximum delay!")

        if not 0 <= jitter <= 1:
            raise ValueError("Invalid jitter!")

        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.backoff_factor = backoff_factor
        self.max_delay = max_delay
        self.jitter = jitter

    # ==========================================
    # STATUS CODE EXTRACTION
    # ==========================================

    @staticmethod
    def get_status_code(error):

        response = getattr(error, "response", None)

        candidates = [
            getattr(error, "status_code", None),
            getattr(error, "code", None),
            getattr(response, "status_code", None)
        ]

        for value in candidates:

            if isinstance(value, bool):
                continue

            if isinstance(value, int):
                code = value

            elif isinstance(value, str) and value.isdigit():
                code = int(value)

            else:
                continue

            if 100 <= code <= 599:
                return code

        return None

    # ==========================================
    # ERROR CLASSIFICATION
    # ==========================================

    def classify_error(self, error):

        status_code = self.get_status_code(error)

        message = str(error).lower()

        permanent_quota = any(
            marker in message
            for marker in self.PERMANENT_QUOTA_MARKERS
        )

        if status_code == 429 and permanent_quota:

            return {
                "retryable": False,
                "status_code": status_code,
                "category": "QUOTA_EXHAUSTED"
            }

        if status_code is not None:

            retryable = (
                status_code in self.RETRYABLE_STATUS_CODES
            )

            return {
                "retryable": retryable,
                "status_code": status_code,
                "category": (
                    "TEMPORARY_API_ERROR"
                    if retryable
                    else "NON_RETRYABLE_API_ERROR"
                )
            }

        if isinstance(error, TimeoutError):

            return {
                "retryable": True,
                "status_code": None,
                "category": "TIMEOUT"
            }

        if isinstance(error, ConnectionError):

            return {
                "retryable": True,
                "status_code": None,
                "category": "CONNECTION_ERROR"
            }

        return {
            "retryable": False,
            "status_code": None,
            "category": "UNKNOWN_ERROR"
        }

    # ==========================================
    # RETRY-AFTER HEADER
    # ==========================================

    @staticmethod
    def get_retry_after(error):

        response = getattr(error, "response", None)

        header_sources = [
            getattr(error, "headers", None),
            getattr(response, "headers", None)
        ]

        for headers in header_sources:

            if headers is None:
                continue

            value = None

            for key, header_value in headers.items():

                if str(key).lower() == "retry-after":

                    value = header_value
                    break

            if value is None:
                continue

            # Retry-After expressed in seconds.

            try:

                seconds = float(value)

                if math.isfinite(seconds) and seconds >= 0:
                    return seconds

            except (TypeError, ValueError, OverflowError):
                pass

            # Retry-After expressed as an HTTP date.

            try:

                retry_date = parsedate_to_datetime(
                    str(value)
                )

                if retry_date.tzinfo is None:

                    retry_date = retry_date.replace(
                        tzinfo=timezone.utc
                    )

                now = datetime.now(timezone.utc)

                return max(
                    0.0,
                    (retry_date - now).total_seconds()
                )

            except (
                TypeError,
                ValueError,
                OverflowError
            ):
                continue

        return None

    # ==========================================
    # EXPONENTIAL BACKOFF
    # ==========================================

    def calculate_delay(
        self,
        retry_number,
        retry_after=None
    ):

        if (
            type(retry_number) is not int
            or retry_number < 1
        ):
            raise ValueError("Invalid retry number!")

        try:

            base_delay = min(
                self.initial_delay
                * self.backoff_factor ** (retry_number - 1),
                self.max_delay
            )

        except OverflowError:

            base_delay = self.max_delay

        jitter_amount = base_delay * self.jitter

        delay = base_delay + random.uniform(
            -jitter_amount,
            jitter_amount
        )

        delay = min(
            max(0.0, delay),
            self.max_delay
        )

        if retry_after is not None:

            if (
                type(retry_after) not in (int, float)
                or not math.isfinite(retry_after)
                or retry_after < 0
            ):
                raise ValueError("Invalid Retry-After value!")

            delay = max(delay, retry_after)

        return delay

    # ==========================================
    # RETRY DECISION
    # ==========================================

    def evaluate(self, error, retries_used):

        if (
            type(retries_used) is not int
            or retries_used < 0
        ):
            raise ValueError("Invalid retry counter!")

        classification = self.classify_error(error)

        result = {
            **classification,
            "should_retry": False,
            "retries_used": retries_used,
            "max_retries": self.max_retries,
            "retry_number": None,
            "retry_after": None,
            "delay_seconds": 0.0,
            "reason": None,
            "error_type": type(error).__name__
        }

        if not classification["retryable"]:

            result["reason"] = "NON_RETRYABLE_ERROR"

            return result

        if retries_used >= self.max_retries:

            result["reason"] = "RETRY_LIMIT_REACHED"

            return result

        retry_after = self.get_retry_after(error)

        result["retry_after"] = retry_after

        # Do not retry earlier than requested by the API.

        if (
            retry_after is not None
            and retry_after > self.max_delay
        ):

            result["reason"] = "RETRY_AFTER_EXCEEDS_LIMIT"

            return result

        retry_number = retries_used + 1

        delay = self.calculate_delay(
            retry_number,
            retry_after
        )

        result.update(
            should_retry=True,
            retry_number=retry_number,
            delay_seconds=delay,
            reason="RETRY_SCHEDULED"
        )

        return result

    # ==========================================
    # WAIT
    # ==========================================

    @staticmethod
    def wait(recovery_decision):

        if recovery_decision.get("should_retry") is not True:

            raise ValueError(
                "Recovery decision does not permit retry!"
            )

        delay = recovery_decision["delay_seconds"]

        if (
            type(delay) not in (int, float)
            or not math.isfinite(delay)
            or delay < 0
        ):
            raise ValueError("Invalid recovery delay!")

        print(
            f"API Recovery: waiting {delay:.2f} seconds...",
            flush=True
        )

        time.sleep(delay)

    # ==========================================
    # CONFIGURATION
    # ==========================================

    def get_config(self):

        return {
            "max_retries": self.max_retries,
            "initial_delay": self.initial_delay,
            "backoff_factor": self.backoff_factor,
            "max_delay": self.max_delay,
            "jitter": self.jitter
        }


# ==============================================
# MANUAL TEST
# ==============================================

if __name__ == "__main__":

    import json

    class MockAPIError(Exception):

        def __init__(self, status_code, message):

            super().__init__(message)

            self.status_code = status_code

    recovery = APIRecovery(jitter=0)

    print("\n========== API RECOVERY TEST ==========")

    print("\nConfiguration:")

    print(
        json.dumps(
            recovery.get_config(),
            indent=4
        )
    )

    print("\nTesting temporary API error:")

    error = MockAPIError(
        503,
        "Service unavailable"
    )

    for retries_used in range(5):

        decision = recovery.evaluate(
            error,
            retries_used
        )

        print(
            f"Retries used: {retries_used} | "
            f"Retry: {decision['should_retry']} | "
            f"Delay: {decision['delay_seconds']}s | "
            f"Reason: {decision['reason']}"
        )

        if retries_used < 4:

            assert decision["should_retry"]

            assert decision["delay_seconds"] == (
                5 * 2 ** retries_used
            )

        else:

            assert not decision["should_retry"]

            assert decision["reason"] == (
                "RETRY_LIMIT_REACHED"
            )

    print("\nTesting permanent API errors:")

    for code in [400, 401, 403, 404]:

        decision = recovery.evaluate(
            MockAPIError(code, "API error"),
            retries_used=0
        )

        print(
            f"HTTP {code}: "
            f"Retry = {decision['should_retry']}"
        )

        assert not decision["should_retry"]

    print("\nTesting rate limit:")

    decision = recovery.evaluate(
        MockAPIError(429, "Too many requests"),
        retries_used=0
    )

    assert decision["should_retry"]

    print("Temporary rate limit: PASS")

    print("\nTesting exhausted quota:")

    decision = recovery.evaluate(
        MockAPIError(429, "insufficient_quota"),
        retries_used=0
    )

    assert not decision["should_retry"]

    print("Permanent quota exhaustion: PASS")

    print("\nTesting unknown error:")

    decision = recovery.evaluate(
        ValueError("Invalid arguments"),
        retries_used=0
    )

    assert not decision["should_retry"]

    print("Unknown error rejection: PASS")

    print("\nAPI Recovery test successful!")
