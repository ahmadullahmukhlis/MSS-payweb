import asyncio,pytest
from pyweb.queue_worker_shutdown_loop import *
class Q:
    def __init__(self,rows):self.rows=iter(rows)
    async def once(self):return next(self.rows,False)
def run(c):return asyncio.run(c)
def test_call():assert run(async_worker_call(lambda:1))==1
def test_stop():
    with pytest.raises(TypeError):run(async_worker_stop(lambda:1))
def test_poll():assert run(async_worker_poll(Q([True])))
def test_drain():assert run(async_worker_drain(Q([True,False]),lambda:False))=={"jobs":1,"reason":"idle"}
def test_backoff():assert run(async_worker_backoff(Q([True]),lambda:False,max_polls=1,max_jobs=1))["jobs"]==1
def test_any():assert run(async_worker_stop_any(lambda:False,lambda:True)())
def test_observed():
    events=[];run(async_worker_observed(Q([True]),lambda:False,observe=events.append,max_polls=1,max_jobs=1))
    assert [v["kind"] for v in events]==["start","job","stop"]
def test_timed():
    ticks=iter([0,1]);assert run(async_worker_timed(Q([]),lambda:True,clock=lambda:next(ticks)))["seconds"]==1
def test_idle():assert run(async_worker_require_idle(Q([]),lambda:False))["reason"]=="idle"
def test_auth():
    with pytest.raises(PermissionError):run(async_worker_authorized(Q([]),lambda:True,actor=None,authorize=lambda _:True))
