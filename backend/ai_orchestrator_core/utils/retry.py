"""
Fault-Tolerant Retry Utilities.

Provides retry decorators and utilities with exponential backoff
for handling transient failures in API calls and external services.
"""

import asyncio
import functools
from typing import Any, Callable, Type, TypeVar

from tenacity import (
    AsyncRetrying,
    RetryError,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    wait_random_exponential,
)

from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


# =============================================================================
# Custom Retry Decorator
# =============================================================================


def retry_with_backoff(
    max_attempts: int = 3,
    min_wait: float = 1.0,
    max_wait: float = 30.0,
    exceptions: tuple[Type[Exception], ...] = (Exception,),
) -> Callable:
    """
    Decorator for automatic retry with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        min_wait: Minimum wait time between retries (seconds)
        max_wait: Maximum wait time between retries (seconds)
        exceptions: Tuple of exception types to retry on

    Returns:
        Decorated function with retry logic

    Example:
        @retry_with_backoff(max_attempts=3)
        async def fetch_data():
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> T:
            attempt = 0
            last_exception: Exception | None = None

            async for attempt_info in AsyncRetrying(
                stop=stop_after_attempt(max_attempts),
                wait=wait_exponential(multiplier=1, min=min_wait, max=max_wait),
                retry=retry_if_exception_type(exceptions),
                reraise=True,
            ):
                with attempt_info:
                    attempt += 1
                    try:
                        return await func(*args, **kwargs)
                    except exceptions as e:
                        last_exception = e
                        logger.warning(
                            "Retry attempt failed",
                            function=func.__name__,
                            attempt=attempt,
                            max_attempts=max_attempts,
                            error=str(e),
                        )
                        raise

            raise last_exception or RuntimeError("Unexpected retry failure")

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> T:
            attempt = 0
            last_exception: Exception | None = None

            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts:
                        wait_time = min(min_wait * (2 ** (attempt - 1)), max_wait)
                        logger.warning(
                            "Retry attempt failed",
                            function=func.__name__,
                            attempt=attempt,
                            max_attempts=max_attempts,
                            wait_time=wait_time,
                            error=str(e),
                        )
                        import time

                        time.sleep(wait_time)
                    else:
                        raise

            raise last_exception or RuntimeError("Unexpected retry failure")

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


# =============================================================================
# Utility Classes
# =============================================================================


class RetryableError(Exception):
    """Exception that should trigger a retry."""

    pass


class NonRetryableError(Exception):
    """Exception that should NOT trigger a retry."""

    pass


class CircuitBreaker:
    """
    Simple circuit breaker pattern implementation.

    Prevents repeated calls to a failing service by "opening"
    the circuit after a threshold of failures.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
    ) -> None:
        """
        Initialize the circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Seconds to wait before trying again
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failures = 0
        self.last_failure_time: float | None = None
        self._is_open = False

    @property
    def is_open(self) -> bool:
        """Check if circuit is open (blocking calls)."""
        if not self._is_open:
            return False

        # Check if we should try to recover
        if self.last_failure_time:
            import time

            elapsed = time.time() - self.last_failure_time
            if elapsed >= self.recovery_timeout:
                return False

        return True

    def record_success(self) -> None:
        """Record a successful call, resetting the circuit."""
        self.failures = 0
        self._is_open = False
        self.last_failure_time = None

    def record_failure(self) -> None:
        """Record a failed call."""
        import time

        self.failures += 1
        self.last_failure_time = time.time()

        if self.failures >= self.failure_threshold:
            self._is_open = True
            logger.warning(
                "Circuit breaker opened",
                failures=self.failures,
                threshold=self.failure_threshold,
            )

    def __call__(self, func: Callable[..., T]) -> Callable[..., T]:
        """Use circuit breaker as a decorator."""

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> T:
            if self.is_open:
                raise NonRetryableError("Circuit breaker is open")

            try:
                result = await func(*args, **kwargs)
                self.record_success()
                return result
            except Exception as e:
                self.record_failure()
                raise

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> T:
            if self.is_open:
                raise NonRetryableError("Circuit breaker is open")

            try:
                result = func(*args, **kwargs)
                self.record_success()
                return result
            except Exception as e:
                self.record_failure()
                raise

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper


# =============================================================================
# Timeout Utilities
# =============================================================================


async def with_timeout(
    coro: Any,
    timeout_seconds: float,
    timeout_message: str = "Operation timed out",
) -> Any:
    """
    Execute a coroutine with a timeout.

    Args:
        coro: Coroutine to execute
        timeout_seconds: Timeout in seconds
        timeout_message: Message for timeout error

    Returns:
        Coroutine result

    Raises:
        TimeoutError: If operation exceeds timeout
    """
    try:
        return await asyncio.wait_for(coro, timeout=timeout_seconds)
    except asyncio.TimeoutError:
        logger.error(
            "Operation timed out",
            timeout_seconds=timeout_seconds,
        )
        raise TimeoutError(timeout_message)


def create_retry_decorator(
    max_attempts: int = 3,
    exceptions: tuple[Type[Exception], ...] = (Exception,),
) -> Callable:
    """
    Create a tenacity retry decorator with standard settings.

    Args:
        max_attempts: Maximum retry attempts
        exceptions: Exceptions to retry on

    Returns:
        Tenacity retry decorator
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_random_exponential(multiplier=1, max=60),
        retry=retry_if_exception_type(exceptions),
        before_sleep=lambda retry_state: logger.warning(
            "Retrying after failure",
            attempt=retry_state.attempt_number,
            wait=retry_state.next_action.sleep if retry_state.next_action else 0,
        ),
    )
