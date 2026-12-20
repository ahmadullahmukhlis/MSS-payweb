from dataclasses import dataclass

@dataclass(frozen=True)
class RetryDecision:
    allowed:bool
    reason:str

def retry_decision(method,*,body_replayable,provider_idempotency=False,application_idempotency=False):
    if any(type(v) is not bool for v in (body_replayable,provider_idempotency,application_idempotency)) or not isinstance(method,str):raise ValueError("Invalid retry policy input")
    method=method.upper()
    if method not in {"GET","HEAD","OPTIONS","PUT","DELETE","POST","PATCH"}:raise ValueError("Invalid method")
    if not body_replayable:return RetryDecision(False,"body-not-replayable")
    if method in {"GET","HEAD","OPTIONS"}:return RetryDecision(True,"safe-method")
    if provider_idempotency:return RetryDecision(True,"provider-idempotency")
    if application_idempotency and method in {"PUT","DELETE"}:return RetryDecision(True,"application-idempotency")
    return RetryDecision(False,"mutation-not-confirmed")

def validate_method(method):
    if not isinstance(method,str) or not method.isascii() or method.upper() not in {"GET","HEAD","OPTIONS","PUT","DELETE","POST","PATCH"}:raise ValueError("Invalid method")
    return method.upper()

def safe_method(method):
    return validate_method(method) in {"GET","HEAD","OPTIONS"}

def mutation_method(method):
    return not safe_method(method)

def idempotency_required(method):
    return mutation_method(method)

def checked_decision(method,*,body_replayable,provider_idempotency=False):
    return retry_decision(validate_method(method),body_replayable=body_replayable,provider_idempotency=provider_idempotency)

def decision_report(method,**options):
    method=validate_method(method);decision=checked_decision(method,**options)
    return {"method":method,"allowed":decision.allowed,"reason":decision.reason}

def retry_allowed(method,*,attempt,max_attempts,**options):
    if type(attempt) is not int or type(max_attempts) is not int or not 1<=attempt<=max_attempts<=100:raise ValueError("Invalid retry budget")
    decision=checked_decision(method,**options)
    return RetryDecision(decision.allowed and attempt<max_attempts,"attempt-budget-exhausted" if decision.allowed and attempt==max_attempts else decision.reason)

def require_retry(method,**options):
    result=checked_decision(method,**options)
    if not result.allowed:raise PermissionError(result.reason)
    return result

def batch_decisions(requests):
    if not isinstance(requests,(tuple,list)) or len(requests)>100:raise ValueError("Invalid request batch")
    return tuple(decision_report(**request) for request in requests)

def retry_summary(requests):
    from collections import Counter
    rows=batch_decisions(requests)
    return {"allowed":sum(r["allowed"] for r in rows),"denied":sum(not r["allowed"] for r in rows),"reasons":dict(Counter(r["reason"] for r in rows))}

