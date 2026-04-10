import time
import random
from typing import Callable, Any, TypeVar
from functools import wraps
from logger import get_logger

logger = get_logger()

T = TypeVar("T")


def retry_with_backoff(
    max_attempts: int = 3,
    initial_wait: float = 1.0,
    backoff_factor: float = 2.0,
    max_wait: float = 60.0,
    jitter: bool = True,
    retriable_exceptions: tuple = (Exception,),
) -> Callable:
    """
    Decorator that retries a function with exponential backoff.
    
    Args:
        max_attempts: Maximum number of retry attempts
        initial_wait: Initial wait time in seconds before first retry
        backoff_factor: Multiplier for wait time after each retry
        max_wait: Maximum wait time between retries
        jitter: Whether to add random jitter to wait time
        retriable_exceptions: Tuple of exceptions to catch and retry on
    
    Returns:
        Decorated function that retries on failure
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            attempt = 0
            wait_time = initial_wait
            
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                except retriable_exceptions as e:
                    attempt += 1
                    if attempt >= max_attempts:
                        logger.error(
                            f"Failed after {max_attempts} attempts on {func.__name__}: {str(e)}"
                        )
                        raise
                    
                    # Calculate wait time with jitter
                    actual_wait = min(wait_time, max_wait)
                    if jitter:
                        actual_wait = actual_wait * (0.5 + random.random())
                    
                    logger.warning(
                        f"Attempt {attempt} failed for {func.__name__}: {str(e)}. "
                        f"Retrying in {actual_wait:.1f}s..."
                    )
                    
                    time.sleep(actual_wait)
                    wait_time *= backoff_factor
        
        return wrapper
    return decorator


class RetryableException(Exception):
    """Base exception for retriable errors."""
    pass


class RateLimitException(RetryableException):
    """Raised when API rate limit is exceeded."""
    pass


class TimeoutException(RetryableException):
    """Raised when API call times out."""
    pass


class APIException(Exception):
    """Raised for non-retriable API errors."""
    pass


def validate_non_empty(value: str, field_name: str) -> str:
    """
    Validate that a string is non-empty.
    
    Args:
        value: String to validate
        field_name: Name of field (for error messages)
    
    Returns:
        The validated string
    
    Raises:
        ValueError: If string is empty
    """
    if not value or not value.strip():
        raise ValueError(f"{field_name} cannot be empty")
    return value.strip()


def truncate_message_history(messages: list, max_tokens: int = 8000) -> list:
    """
    Truncate message history to avoid exceeding token limits.
    Keeps the most recent messages and removes oldest ones.
    
    Args:
        messages: List of message dictionaries
        max_tokens: Approximate maximum tokens to keep
    
    Returns:
        Truncated message list
    """
    if len(messages) <= 2:
        return messages
    
    # Rough estimate: ~4 characters per token
    total_chars = sum(len(msg.get("content", "")) for msg in messages)
    estimated_tokens = total_chars // 4
    
    if estimated_tokens <= max_tokens:
        return messages
    
    logger.warning(
        f"Message history ({estimated_tokens} tokens) exceeds limit ({max_tokens}). "
        f"Removing oldest messages."
    )
    
    # Keep first message (system context) and remove from middle
    if len(messages) > 1:
        # Calculate how many messages we need to keep
        keep_ratio = max_tokens / estimated_tokens
        keep_count = max(2, int(len(messages) * keep_ratio))
        
        # Keep first message and last N messages
        return messages[0:1] + messages[max(1, len(messages) - keep_count + 1):]
    
    return messages
