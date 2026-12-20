"""Timezone-aware instant windows with explicit endpoint semantics."""
from datetime import datetime, timezone, timedelta
from .validation_temporal import valid_instant


def _utc(value):
    if not valid_instant(value):
        raise ValueError("Expected timezone-aware instant")
    instant = datetime.fromisoformat(value) if isinstance(value, str) else value
    return instant.astimezone(timezone.utc)


class InstantWindow:
    def __init__(self, start, end, *, include_end=False, max_seconds=None):
        if type(include_end) is not bool:
            raise TypeError("Expected boolean endpoint policy")
        self.start, self.end = _utc(start), _utc(end)
        if self.end < self.start:
            raise ValueError("Reversed window")
        self.include_end = include_end
        if max_seconds is not None:
            if type(max_seconds) is not int or max_seconds < 0:
                raise ValueError("Invalid duration budget")
            if self.end - self.start > timedelta(seconds=max_seconds):
                raise ValueError("Window exceeds duration budget")

    def contains(self, value):
        current = _utc(value)
        return self.start <= current and (current <= self.end if self.include_end else current < self.end)

    def remaining(self, value):
        return max(timedelta(0), self.end - max(self.start, _utc(value)))
