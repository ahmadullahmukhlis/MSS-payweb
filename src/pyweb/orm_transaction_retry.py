import time
from sqlalchemy.exc import DBAPIError

def transact(db,operation,*,attempts=3,delay=.05,sleep=time.sleep):
    if type(attempts) is not int or not 1<=attempts<=10 or not 0<=delay<=5:
        raise ValueError("Invalid retry configuration")
    for attempt in range(attempts):
        try:
            with db.transaction() as session:
                result=operation(session)
            return result
        except DBAPIError as exc:
            original=exc.orig
            state=getattr(original,"sqlstate",None) or getattr(original,"pgcode",None)
            args=getattr(original,"args",())
            retryable=state in {"40001","40P01"} or bool(args and args[0] in (1205,1213))
            if not retryable or attempt+1==attempts: raise
            sleep(min(5,delay*2**attempt))

def retry_sqlstate(error):
    if not isinstance(error,DBAPIError):return None
    return getattr(error.orig,"sqlstate",None) or getattr(error.orig,"pgcode",None)

def retry_is_transient(error):
    if not isinstance(error,DBAPIError) or error.connection_invalidated:return False
    args=getattr(error.orig,"args",())
    return retry_sqlstate(error) in ("40001","40P01") or bool(args and args[0] in (1205,1213))

def retry_policy(attempts=3,delay=.05,cap=5):
    from math import isfinite
    if type(attempts) is not int or not 1<=attempts<=10 or any(type(v) not in (int,float) or not isfinite(v) for v in (delay,cap)) or not 0<=delay<=cap<=5:raise ValueError("Invalid retry policy")
    return {"attempts":attempts,"delay":delay,"cap":cap}

def retry_delays(policy):
    policy=retry_policy(**policy)
    return tuple(min(policy["cap"],policy["delay"]*2**i) for i in range(policy["attempts"]-1))

def retry_report(error,attempt,policy):
    policy=retry_policy(**policy)
    if type(attempt) is not int or not 1<=attempt<=policy["attempts"]:raise ValueError("Invalid attempt")
    retry=retry_is_transient(error) and attempt<policy["attempts"]
    return {"attempt":attempt,"retry":retry,"sqlstate":retry_sqlstate(error),"delay":retry_delays(policy)[attempt-1] if retry else None}

def transact_observed(db,operation,policy,*,observe=lambda row:None,sleep=time.sleep):
    from .orm_tools import sync_call
    policy=retry_policy(**policy)
    for attempt in range(1,policy["attempts"]+1):
        try:
            with db.transaction() as session:result=sync_call(operation,session)
            return result
        except DBAPIError as exc:
            row=retry_report(exc,attempt,policy)
            sync_call(observe,row)
            if not row["retry"]:raise
            sleep(row["delay"])

def retry_budget_seconds(policy):
    return sum(retry_delays(policy))

def retry_require_budget(policy,maximum):
    from math import isfinite
    if type(maximum) not in (int,float) or not isfinite(maximum) or maximum<0 or retry_budget_seconds(policy)>maximum:raise ValueError("Retry budget exceeded")
    return retry_policy(**policy)

def retry_service(db,policy,*,observe=lambda row:None,sleep=time.sleep):
    policy=retry_policy(**policy)
    return lambda operation:transact_observed(db,operation,policy,observe=observe,sleep=sleep)

def retry_outcome_counts(reports):
    from collections import Counter
    return dict(Counter("retry" if r["retry"] else "terminal" for r in reports))
