"""Async database transaction retry with explicit replay and commit boundaries."""
import asyncio
from dataclasses import dataclass
from inspect import isawaitable
from math import isfinite
from random import random
from sqlalchemy.exc import DBAPIError
from .database_async_session import async_call
from .database_async_commit_hooks import AsyncCommitHooks, _execute
from .database_transaction_retry_classification import retry_schedule,retry_decision_for_dialect

class TransactionDeadlineExceeded(TimeoutError):
    """A deadline failure with the last known transaction phase.

    committed is True after confirmed commit, False before commit was
    attempted, and None if the commit outcome cannot be determined.
    """
    def __init__(self,phase,committed):
        super().__init__("Transaction deadline exceeded during "+phase)
        self.phase=phase
        self.committed=committed


def _elapsed(timer):
    end=timer.when()
    return timer.expired() or (end is not None and asyncio.get_running_loop().time()>=end)

def _check_deadline(timer,phase,committed):
    if _elapsed(timer):raise TransactionDeadlineExceeded(phase,committed)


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

    async def run(self,factory,callback,*,dialect,replay_safe=False,observe=None,jitter=random,pause=asyncio.sleep,
                  with_hooks=False,maximum_hooks=100,deadline=None):
        """Each retry opens a fresh transaction. No retry of disconnects.

        The callback must be replay-safe and must not commit or roll back.
        External side effects should be performed only after this returns.
        """
        if replay_safe is not True:raise ValueError("Explicit replay safety required")
        if dialect not in ("postgresql","mysql","mariadb","sqlite"):raise ValueError("Invalid dialect")
        if not all(callable(fn) for fn in (factory,callback,jitter,pause)) or observe is not None and not callable(observe):
            raise TypeError("Invalid retry callbacks")
        if type(with_hooks) is not bool or type(maximum_hooks) is not int or not 1<=maximum_hooks<=1000:
            raise ValueError("Invalid commit hook policy")
        if deadline is not None and (type(deadline) not in (int,float) or not isfinite(deadline) or not 0<deadline<=3600):
            raise ValueError("Invalid operation deadline")
        timer=asyncio.timeout(deadline)
        state={"phase":"admission","committed":False}
        try:
            async with timer:
                result=await self._attempts(factory,callback,dialect,observe,jitter,pause,with_hooks,maximum_hooks,timer,state)
                _check_deadline(timer,**state)
                return result
        except Exception as exc:
            if _elapsed(timer) and not isinstance(exc,TransactionDeadlineExceeded):
                raise TransactionDeadlineExceeded(**state) from exc
            raise

    async def _attempts(self,factory,callback,dialect,observe,jitter,pause,with_hooks,maximum_hooks,timer,state):
        schedule=retry_schedule(self.attempts,base=self.base,cap=self.cap)
        spent=0.0
        for attempt in range(1,self.attempts+1):
            state.update(phase='admission',committed=False)
            _check_deadline(timer,**state)
            committed=False
            hooks=None
            rows=()
            entered=False
            try:
                async with factory() as session:
                    _check_deadline(timer,**state)
                    async with session.begin():
                        entered=True
                        state.update(phase='callback')
                        _check_deadline(timer,**state)
                        transaction=session.get_transaction()
                        if session.get_bind().dialect.name!=dialect:
                            raise ValueError("Database dialect mismatch")
                        if with_hooks:
                            hooks=AsyncCommitHooks(session,maximum=maximum_hooks)
                            result=await async_call(callback,session,hooks)
                        else:
                            result=await async_call(callback,session)
                        _check_deadline(timer,**state)
                        if not transaction.is_active or session.get_transaction() is not transaction:
                            raise RuntimeError("Callback ended its transaction")
                        if hooks is not None:rows=hooks._seal()
                        state.update(phase='commit',committed=None)
                    committed=True
                    state.update(phase='cleanup',committed=True)
            except BaseException as error:
                if hooks is not None:
                    if committed:
                        hooks._committed=True
                        hooks._skip("cleanup-failed")
                    elif state["committed"] is None:
                        hooks._committed=None
                        hooks._skip("commit-unknown")
                    else:hooks._discard()
                # Never replay after a successful transaction exit, including
                # errors from session cleanup. Hooks are not durable.
                if isinstance(error,Exception):_check_deadline(timer,**state)
                if committed or not entered or not isinstance(error,DBAPIError):raise

                decision=retry_decision_for_dialect(error,dialect,attempt=attempt,max_attempts=self.attempts,
                                                   retry_lock_unavailable=self.retry_lock_unavailable)
                if not decision["retry"]:raise
                state.update(phase='retry_wait',committed=False)
                value=jitter()
                if type(value) not in (int,float) or not isfinite(value) or not 0<=value<=1:
                    raise ValueError("Invalid jitter")
                delay=schedule[attempt-1]*value
                if spent+delay>self.maximum_wait:raise
                if observe is not None:
                    event=observe({"attempt":attempt,"reason":decision["reason"],"delay":delay})
                    if isawaitable(event):await event
                _check_deadline(timer,**state)
                await async_call(pause,delay)
                _check_deadline(timer,**state)
                spent+=delay
                continue
            if hooks is not None:
                hooks._committed=True
                hooks._state="committed"
            _check_deadline(timer,**state)
            if hooks is not None:
                state.update(phase="after_commit")
                async def guarded(callback):
                    _check_deadline(timer,**state)
                    result=await async_call(callback)
                    _check_deadline(timer,**state)
                    return result
                from functools import partial
                try:await _execute(tuple((key,partial(guarded,cb)) for key,cb in rows),outcomes=hooks._outcomes)
                except Exception:
                    hooks._skip("callback-failed")
                    _check_deadline(timer,**state)
                    raise
                except BaseException:
                    hooks._skip("callback-interrupted")
                    raise
            _check_deadline(timer,**state)
            return result

    async def authorized(self,factory,callback,*,actor,authorize,authorization_timeout=30,**options):
        """Authorization and retries share an explicitly supplied deadline."""
        if actor is None or not callable(authorize):raise PermissionError("Transaction denied")
        if type(authorization_timeout) not in (int,float) or not isfinite(authorization_timeout) or not 0<authorization_timeout<=300:
            raise ValueError("Invalid authorization deadline")
        deadline=options.get("deadline")
        if deadline is not None and (type(deadline) not in (int,float) or not isfinite(deadline) or not 0<deadline<=3600):
            raise ValueError("Invalid operation deadline")
        loop=asyncio.get_running_loop()
        end=None if deadline is None else loop.time()+deadline
        timer=asyncio.timeout_at(min(loop.time()+authorization_timeout,end) if end is not None else loop.time()+authorization_timeout)
        try:
            async with timer:
                allowed=authorize(actor)
                if isawaitable(allowed):allowed=await allowed
                _check_deadline(timer,"authorization",False)
        except Exception as exc:
            if _elapsed(timer) and not isinstance(exc,TransactionDeadlineExceeded):
                raise TransactionDeadlineExceeded("authorization",False) from exc
            raise
        _check_deadline(timer,"authorization",False)
        if allowed is not True:raise PermissionError("Transaction denied")
        if end is not None:
            remaining=end-loop.time()
            if remaining<=0:raise TransactionDeadlineExceeded("authorization",False)
            options["deadline"]=remaining
        return await self.run(factory,callback,**options)
