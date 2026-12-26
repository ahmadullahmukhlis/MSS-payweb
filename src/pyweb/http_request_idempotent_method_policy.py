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

def retry_budget_policy(*,max_attempts=3,max_elapsed=30):
    from math import isfinite
    if type(max_attempts) is not int or not 1<=max_attempts<=100 or type(max_elapsed) not in (int,float) or not isfinite(max_elapsed) or max_elapsed<=0:raise ValueError("Invalid retry budget")
    return {"max_attempts":max_attempts,"max_elapsed":max_elapsed}

def retry_elapsed_budget(elapsed,*,max_elapsed):
    from math import isfinite
    retry_budget_policy(max_elapsed=max_elapsed)
    if type(elapsed) not in (int,float) or not isfinite(elapsed) or elapsed<0:raise ValueError("Invalid elapsed time")
    return max(0,max_elapsed-elapsed)

def retry_same_operation(original,current):
    from .http_idempotency_fingerprint import envelope_validate_v2,envelope_decision_v2
    return envelope_decision_v2(envelope_validate_v2(original),envelope_validate_v2(current))=="match"

def retry_contract_decision(method,*,body_replayable,provider_idempotency=False,application_idempotency=False,original=None,current=None):
    result=retry_decision(method,body_replayable=body_replayable,provider_idempotency=provider_idempotency,application_idempotency=application_idempotency)
    if result.allowed and mutation_method(method):
        if original is None or current is None or not retry_same_operation(original,current):return RetryDecision(False,"operation-changed")
    return result

def retry_budget_decision(method,*,attempt,elapsed,delay=0,max_attempts=3,max_elapsed=30,**contract):
    from math import isfinite
    retry_budget_policy(max_attempts=max_attempts,max_elapsed=max_elapsed)
    if type(attempt) is not int or not 1<=attempt<=max_attempts or type(delay) not in (int,float) or not isfinite(delay) or delay<0:raise ValueError("Invalid retry attempt")
    remaining=retry_elapsed_budget(elapsed,max_elapsed=max_elapsed)
    result=retry_contract_decision(method,**contract)
    if not result.allowed:return result
    if attempt>=max_attempts:return RetryDecision(False,"attempt-budget-exhausted")
    if remaining<=delay:return RetryDecision(False,"elapsed-budget-exhausted")
    return result

def retry_contract_report(method,**options):
    result=retry_budget_decision(method,**options)
    return {"method":validate_method(method),"allowed":result.allowed,"reason":result.reason}

def retry_contract_require(method,**options):
    result=retry_budget_decision(method,**options)
    if not result.allowed:raise PermissionError(result.reason)
    return result

def retry_status_eligible(status):
    if type(status) is not int or not 100<=status<=599:raise ValueError("Invalid status")
    return status in (408,425,429,502,503,504)

def retry_response_decision(method,status,**options):
    eligible=retry_status_eligible(status)
    result=retry_budget_decision(method,**options)
    return result if not result.allowed or eligible else RetryDecision(False,"status-not-retryable")

def retry_contract_execute(method,status,operation,**options):
    if not callable(operation):raise TypeError("Expected operation")
    decision=retry_response_decision(method,status,**options)
    if not decision.allowed:raise PermissionError(decision.reason)
    return operation()


async def retry_contract_execute_async(method,status,operation,**options):
    """Execute an admitted replay operation and await its result."""
    from inspect import isawaitable
    if not callable(operation):raise TypeError("Expected operation")
    decision=retry_response_decision(method,status,**options)
    if not decision.allowed:raise PermissionError(decision.reason)
    value=operation()
    return await value if isawaitable(value) else value
