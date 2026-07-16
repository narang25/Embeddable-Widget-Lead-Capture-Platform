import time
from collections import defaultdict
from threading import Lock


class RateLimiter:
    """
    In-memory sliding window rate limiter.
    Tracks requests per key (IP + widget_id) within a time window.
    """

    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def is_rate_limited(self, key: str) -> bool:
        """
        Check if a key has exceeded the rate limit.
        Returns True if rate-limited, False otherwise.
        """
        now = time.time()
        cutoff = now - self.window_seconds

        with self._lock:
            # Remove expired timestamps
            self._requests[key] = [t for t in self._requests[key] if t > cutoff]

            if len(self._requests[key]) >= self.max_requests:
                return True

            self._requests[key].append(now)
            return False

    def reset(self):
        """Clear all tracked requests (useful for testing)."""
        with self._lock:
            self._requests.clear()


# Global rate limiter instance: 10 submissions per IP+widget per 60 seconds
rate_limiter = RateLimiter(max_requests=10, window_seconds=60)
