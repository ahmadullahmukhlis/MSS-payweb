"""Explicit SQLite busy retries for whole, replay-safe transactions.

Only SQLite's numeric BUSY family is eligible. The operation must not
perform external effects; defer those until the successful commit.
"""
from dataclasses import dataclass
import math
import sqlite3
import time
from sqlalchemy.exc import DBAPIError
from .orm_tools import sync_call
from .database_transaction_after_commit_hooks import CommitCallbacks

def sqlite_busy(error):
    if not isinstance(error,DBAPIError) or error.connection_invalidated:
        return False
    if not isinstance(error.orig,sqlite3.OperationalError):
        return False
    code=getattr(error.orig,"sqlite_errorcode",None)
    return type(code) is int and code>=0 and code&255==sqlite3.SQLITE_BUSY

@dataclass(frozen=True)
class SQLiteRetryPolicy:
    attempts:int=3
    base:float=.05
    cap:float=1
    maximum_wait:float=2
    def __post_init__(self):
        if (type(self.attempts) is not int or not 1<=self.attempts<=20
                or any(type(v) not in (int,float) or not math.isfinite(v)
                       for v in (self.base,self.cap,self.maximum_wait))
                or not 0<=self.base<=self.cap<=60 or not 0<=self.maximum_wait<=120):
            raise ValueError("Invalid SQLite retry policy")
    def delay(self,attempt):
        if type(attempt) is not int or not 1<=attempt<self.attempts:
            raise ValueError("Invalid retry attempt")
        return min(self.cap,self.base*2**(attempt-1))
    def schedule(self):
        result=[];spent=0
        for attempt in range(1,self.attempts):
            delay=self.delay(attempt)
            if spent+delay>self.maximum_wait:break
            result.append(delay);spent+=delay
        return tuple(result)

def run_sqlite_retry(db,operation,*,policy=None,sleep=time.sleep,observe=None,maximum_callbacks=100):
    """Return committed value and retry receipts; never retry post-commit hooks.

    Wait budget covers requested backoff only, not database execution time.
    """
    policy=SQLiteRetryPolicy() if policy is None else policy
    if not isinstance(policy,SQLiteRetryPolicy):
        raise TypeError("Expected SQLite retry policy")
    if db.engine.dialect.name!="sqlite":
        raise NotImplementedError("SQLite required")
    if not callable(operation) or not callable(sleep) or observe is not None and not callable(observe):
        raise TypeError("Invalid retry callbacks")
    delays=policy.schedule()
    receipts=[]
    for attempt in range(1,policy.attempts+1):
        hooks=CommitCallbacks(maximum_callbacks)
        try:
            with db.transaction() as session:
                value=sync_call(operation,session,hooks)
        except BaseException as error:
            hooks.discard()
            if not sqlite_busy(error) or attempt>len(delays):raise
            receipt={"attempt":attempt,"reason":"sqlite_busy","delay":delays[attempt-1]}
            if observe is not None:sync_call(observe,dict(receipt))
            sync_call(sleep,receipt["delay"])
            receipts.append(receipt)
        else:
            # Exceptions here must never enter the transaction retry handler.
            hooks.execute()
            return {"value":value,"attempts":attempt,"retries":tuple(receipts),
                    "wait_seconds":sum(r["delay"] for r in receipts)}
