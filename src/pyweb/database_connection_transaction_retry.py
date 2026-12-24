from sqlalchemy.exc import DBAPIError
import time
def run_transaction(db,callback,*,attempts=3,sleep=time.sleep):
    if type(attempts) is not int or not 1<=attempts<=5:raise ValueError("Invalid attempt limit")
    if db.engine.dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    from .orm_tools import sync_call
    if not callable(callback) or not callable(sleep):raise TypeError("Expected transaction callbacks")
    for index in range(attempts):
        try:
            with db.transaction() as session:return sync_call(callback,session)
        except DBAPIError as exc:
            if not transaction_retryable(exc) or index+1==attempts:raise
            sync_call(sleep,min(0.05*2**index,1))

def transaction_retry_policy(*,attempts=3,base=0.05,cap=1):
    import math
    if type(attempts) is not int or not 1<=attempts<=5 or any(type(v) not in (int,float) or not math.isfinite(v) for v in (base,cap)) or not 0<=base<=cap<=10:raise ValueError("Invalid retry policy")
    return {"attempts":attempts,"base":base,"cap":cap}

def transaction_sqlstate(error):
    if not isinstance(error,DBAPIError):return None
    return getattr(error.orig,"sqlstate",None) or getattr(error.orig,"pgcode",None)

def transaction_retryable(error):
    return isinstance(error,DBAPIError) and not error.connection_invalidated and transaction_sqlstate(error) in ("40001","40P01")

def transaction_delay(policy,attempt,*,random_value=1):
    import math
    policy=transaction_retry_policy(**policy)
    if type(attempt) is not int or not 1<=attempt<policy["attempts"] or type(random_value) not in (int,float) or not math.isfinite(random_value) or not 0<=random_value<=1:raise ValueError("Invalid retry delay")
    return min(policy["cap"],policy["base"]*2**(attempt-1))*random_value

def transaction_retry_schedule(policy):
    policy=transaction_retry_policy(**policy)
    return tuple(transaction_delay(policy,i) for i in range(1,policy["attempts"]))

def transaction_retry_event(attempt,error,delay):
    return {"attempt":attempt,"sqlstate":transaction_sqlstate(error),"delay":delay}

def retry_transaction_checked(db,callback,*,policy=None,pause=time.sleep,random=None,observe=None):
    from .orm_tools import sync_call
    from random import random as jitter
    policy=transaction_retry_policy(**(policy or {}))
    random=jitter if random is None else random
    if not all(callable(v) for v in (callback,pause,random)) or observe is not None and not callable(observe):raise TypeError("Expected callbacks")
    if db.engine.dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    for attempt in range(1,policy["attempts"]+1):
        try:
            with db.transaction() as session:return sync_call(callback,session)
        except DBAPIError as exc:
            if not transaction_retryable(exc) or attempt==policy["attempts"]:raise
            delay=transaction_delay(policy,attempt,random_value=sync_call(random))
            if observe is not None:sync_call(observe,transaction_retry_event(attempt,exc,delay))
        sync_call(pause,delay)

def retry_transaction_with_hooks(db,callback,*,maximum=100,**options):
    from .database_transaction_after_commit_hooks import CommitCallbacks
    from .orm_tools import sync_call
    def execute(session):
        hooks=CommitCallbacks(maximum)
        result=sync_call(callback,session,hooks)
        return result,hooks
    result,hooks=retry_transaction_checked(db,execute,**options)
    hooks.execute()
    return result

def retry_transaction_authorized(db,callback,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor) is not True:raise PermissionError("Transaction denied")
    return retry_transaction_checked(db,callback,**options)

def retry_transaction_factory(db,*,policy=None,pause=time.sleep,observe=None):
    policy=transaction_retry_policy(**(policy or {}))
    return lambda callback:retry_transaction_checked(db,callback,policy=policy,pause=pause,observe=observe)
