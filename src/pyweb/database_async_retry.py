"""Async database transaction retry with explicit replay and commit boundaries."""
import asyncio
from dataclasses import dataclass
from inspect import isawaitable
from math import isfinite
from random import random
from sqlalchemy.exc import DBAPIError
from .database_async_session import async_transaction,async_call
from .database_transaction_retry_classification import retry_schedule,retry_decision_for_dialect


@dataclass(frozen=True)
class AsyncTransactionRetry:
    attempts:int=3
    base:float=.05
    cap:float=1
    maximum_wait:float=10
    retry_lock_unavailable:bool=False

    def __post_init__(self):
        retry_schedule(self.attempts,base=self.base,cap=self.cap)
        if type(self.maximum_wait) not in (int,float) or not isfinite(self.maximum_wait) or not 0<=self.maximum_wait<=3600 or type(self.retry_lock_unavailable) is not bool:
            raise ValueError("Invalid retry budget")

    async def run(self,factory,callback,*,dialect,replay_safe=False,observe=None,jitter=random,pause=asyncio.sleep):
        """Each retry opens a fresh transaction. No retry of disconnects.

        The callback must be replay-safe and must not commit or roll back.
        External side effects should be performed only after this returns.
        """
        if replay_safe is not True:raise ValueError("Explicit replay safety required")
        if dialect not in ("postgresql","mysql","mariadb","sqlite"):raise ValueError("Invalid dialect")
        if not all(callable(fn) for fn in (factory,callback,jitter,pause)) or observe is not None and not callable(observe):
            raise TypeError("Invalid retry callbacks")
        schedule=retry_schedule(self.attempts,base=self.base,cap=self.cap)
        spent=0.0
        for attempt in range(1,self.attempts+1):
            try:
                async with async_transaction(factory) as session:
                    transaction=session.get_transaction()
                    if session.get_bind().dialect.name!=dialect:
                        raise ValueError("Database dialect mismatch")
                    result=await async_call(callback,session)
                    if not transaction.is_active or session.get_transaction() is not transaction:
                        raise RuntimeError("Callback ended its transaction")
                return result
            except DBAPIError as error:
                decision=retry_decision_for_dialect(error,dialect,attempt=attempt,max_attempts=self.attempts,
                                                   retry_lock_unavailable=self.retry_lock_unavailable)
                if not decision["retry"]:raise
                value=jitter()
                if type(value) not in (int,float) or not isfinite(value) or not 0<=value<=1:
                    raise ValueError("Invalid jitter")
                delay=schedule[attempt-1]*value
                if spent+delay>self.maximum_wait:raise
                if observe is not None:
                    event=observe({"attempt":attempt,"reason":decision["reason"],"delay":delay})
                    if isawaitable(event):await event
                await async_call(pause,delay)
                spent+=delay

    async def authorized(self,factory,callback,*,actor,authorize,**options):
        if actor is None or not callable(authorize):raise PermissionError("Transaction denied")
        allowed=authorize(actor)
        if isawaitable(allowed):allowed=await allowed
        if allowed is not True:raise PermissionError("Transaction denied")
        return await self.run(factory,callback,**options)
