"""Compute retry decisions without sleeping or issuing requests."""
from dataclasses import dataclass
from math import isfinite
from .retry_scheduling import exponential_delay, retryable_status

@dataclass(frozen=True)
class RetryDecision:
    delay: float | None
    reason: str

def retry_decision(*, attempt, maximum_attempts, elapsed, budget, base, cap,
                   status, idempotent, retry_after=None, minimum_attempt_time=0):
    for value in (elapsed, budget, base, cap, minimum_attempt_time):
        if type(value) not in (int, float) or not isfinite(value) or value < 0:
            raise ValueError("Invalid retry timing")
    if type(attempt) is not int or type(maximum_attempts) is not int or not 1 <= attempt <= maximum_attempts <= 10000:
        raise ValueError("Invalid attempt inventory")
    if base > cap or type(idempotent) is not bool or type(status) is not int or not 100 <= status <= 599:
        raise ValueError("Invalid retry policy")
    if retry_after is not None:
        if type(retry_after) not in (int,float) or not isfinite(retry_after) or retry_after < 0:
            raise ValueError("Invalid Retry-After")
    if not idempotent:
        return RetryDecision(None, "non_idempotent")
    if not retryable_status(status):
        return RetryDecision(None, "status")
    if attempt == maximum_attempts:
        return RetryDecision(None, "attempt_limit")
    delay = exponential_delay(attempt, base, cap)
    if retry_after is not None:
        delay = max(delay, retry_after)
        if delay > cap:
            return RetryDecision(None, "server_delay_exceeds_cap")
    if elapsed + delay + minimum_attempt_time > budget:
        return RetryDecision(None, "deadline")
    return RetryDecision(delay, "retry")
