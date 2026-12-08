from dataclasses import dataclass

@dataclass(frozen=True)
class RetryDecision:
    allowed:bool
    reason:str

def retry_decision(method,*,body_replayable,provider_idempotency=False):
    if type(body_replayable) is not bool or type(provider_idempotency) is not bool or not isinstance(method,str):raise ValueError("Invalid retry policy input")
    method=method.upper()
    if method not in {"GET","HEAD","OPTIONS","PUT","DELETE","POST","PATCH"}:raise ValueError("Invalid method")
    if not body_replayable:return RetryDecision(False,"body-not-replayable")
    if method in {"GET","HEAD","OPTIONS"}:return RetryDecision(True,"safe-method")
    if provider_idempotency:return RetryDecision(True,"provider-idempotency")
    return RetryDecision(False,"mutation-not-confirmed")
