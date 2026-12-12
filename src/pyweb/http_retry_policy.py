"""Bounded retry policy for synchronous HTTP transports."""
from dataclasses import dataclass
from time import sleep
from typing import Callable

@dataclass(frozen=True)
class RetryPolicy:
    attempts: int = 3
    delay: float = 0.25
    maximum_delay: float = 5.0
    statuses: frozenset[int] = frozenset({429, 502, 503, 504})
    methods: frozenset[str] = frozenset({"GET", "HEAD", "OPTIONS"})

    def __post_init__(self):
        if self.attempts < 1 or not 0 <= self.delay <= self.maximum_delay:
            raise ValueError("Invalid retry configuration")

    def execute(self, method: str, send: Callable, *, wait: Callable = sleep):
        for attempt in range(self.attempts):
            response = send()
            if (method.upper() not in self.methods
                or response.status_code not in self.statuses
                or attempt + 1 == self.attempts):
                return response
            response.close()
            wait(min(self.maximum_delay, self.delay * 2 ** attempt))
