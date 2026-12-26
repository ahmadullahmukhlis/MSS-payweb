import time
from sqlalchemy.exc import DBAPIError
from .orm_tools import sync_call


def transact(db,operation,*,attempts=3,delay=.05,sleep=time.sleep):
    """Retry known transaction conflicts only, never ambiguous connection loss."""
    policy=retry_policy(attempts=attempts,delay=delay)
    return transact_observed(db,operation,policy,sleep=sleep)

def retry_sqlstate(error):
    if not isinstance(error,DBAPIError):return None
    return getattr(error.orig,"sqlstate",None) or getattr(error.orig,"pgcode",None)

def retry_is_transient(error):
    if not isinstance(error,DBAPIError) or error.connection_invalidated:return False
    from .database_transaction_retry_classification import transaction_retry_reason
    return transaction_retry_reason(error,mysql=True,retry_lock_unavailable=True) is not None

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
    if not all(callable(fn) for fn in (operation,observe,sleep)):
        raise TypeError("Expected transaction callbacks")
    for attempt in range(1,policy["attempts"]+1):
        try:
            with db.transaction() as session:result=sync_call(operation,session)
            return result
        except DBAPIError as exc:
            row=retry_report(exc,attempt,policy)
            sync_call(observe,row)
            if not row["retry"]:raise
            sync_call(sleep,row["delay"])

def retry_budget_seconds(policy):
    return sum(retry_delays(policy))

def retry_require_budget(policy,maximum):
    from math import isfinite
    if type(maximum) not in (int,float) or not isfinite(maximum) or maximum<0 or retry_budget_seconds(policy)>maximum:raise ValueError("Retry budget exceeded")
    return retry_policy(**policy)

def retry_service(db,policy,*,observe=lambda row:None,sleep=time.sleep,max_wait=None):
    policy=retry_policy(**policy) if max_wait is None else retry_require_budget(policy,max_wait)
    return lambda operation:transact_observed(db,operation,policy,observe=observe,sleep=sleep)

def retry_outcome_counts(reports):
    from collections import Counter
    return dict(Counter("retry" if r["retry"] else "terminal" for r in reports))


async def transact_async_observed(session_factory,operation,policy,*,observe=None,sleep=None,max_wait=None):
    """Retry a fresh async transaction only for classified database conflicts."""
    import asyncio
    from inspect import isawaitable
    from sqlalchemy.ext.asyncio import AsyncSession
    policy=retry_policy(**policy) if max_wait is None else retry_require_budget(policy,max_wait)
    observe=(lambda row:None) if observe is None else observe
    sleep=asyncio.sleep if sleep is None else sleep
    if not all(callable(fn) for fn in (session_factory,operation,observe,sleep)):
        raise TypeError("Expected transaction callbacks")
    async def invoke(fn,*args):
        result=fn(*args)
        return await result if isawaitable(result) else result
    for attempt in range(1,policy["attempts"]+1):
        try:
            async with session_factory() as session:
                if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
                async with session.begin():
                    result=await invoke(operation,session)
                return result
        except DBAPIError as exc:
            row=retry_report(exc,attempt,policy)
            await invoke(observe,dict(row))
            if not row["retry"]:raise
            await invoke(sleep,row["delay"])
