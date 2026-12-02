"""Limit how many chat requests one client can send in a minute."""
import time
from collections import defaultdict, deque

from fastapi import Request

from app.config import get_settings
from app.utils.errors import AppError

_hits: dict[str, deque[float]] = defaultdict(deque)


def rate_limit(request: Request) -> None:
    limit = get_settings().rate_limit_per_minute
    key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = _hits[key]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= limit:
        raise AppError(429, "rate_limited", "Too many requests. Please wait a minute and try again.")
    window.append(now)
