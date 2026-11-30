import math
import time
from collections.abc import Callable

from playwright.sync_api import Locator, TimeoutError as PlaywrightTimeoutError


class DeadlineActions:
    @staticmethod
    def _is_enabled_before_deadline(
        locator: Locator, deadline: float | None
    ) -> bool:
        if deadline is None:
            return locator.is_enabled()
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            return False
        return locator.is_enabled(timeout=max(1, math.ceil(remaining_seconds * 1000)))

    @staticmethod
    def _remaining_timeout_ms(
        deadline: float | None,
        max_timeout_ms: int,
    ) -> int:
        if deadline is None:
            return max_timeout_ms
        remaining_ms = int((deadline - time.monotonic()) * 1000)
        return max(0, min(max_timeout_ms, remaining_ms))

    @classmethod
    def _run_with_deadline(
        cls,
        action: Callable[..., None],
        deadline: float | None,
        *args: object,
        max_timeout_ms: int,
        **kwargs: object,
    ) -> bool:
        timeout_ms = cls._remaining_timeout_ms(deadline, max_timeout_ms)
        if timeout_ms == 0:
            return False
        deadline_limited = (
            deadline is not None and timeout_ms < max_timeout_ms
        )
        try:
            action(*args, timeout=timeout_ms, **kwargs)
        except PlaywrightTimeoutError:
            if deadline_limited or (
                deadline is not None and time.monotonic() >= deadline
            ):
                return False
            raise
        return deadline is None or time.monotonic() < deadline
