import asyncio
import pytest
from pyweb.reactive_action_observation_adapter import *
ROW={"component":"Cart","action":"add","status":"completed","seconds":2.0}
def test_identity():
    assert observation_identity("Cart","add")==("Cart","add")
def test_time():
    assert observation_time(lambda:1)==1
def test_event():
    assert observation_event("Cart","add","completed",2)==ROW
def test_sync():
    rows=[];clock=iter([1,3])
    handler=strict_observed_action(lambda u,d:d,rows.append,component="Cart",action="add",clock=lambda:next(clock))
    assert handler("u",{"secret":"x"})=={"secret":"x"}
    assert rows==[ROW]
def test_async():
    rows=[];clock=iter([1,3])
    async def action(u,d): return d
    handler=observed_async_action(action,rows.append,component="Cart",action="add",clock=lambda:next(clock))
    assert asyncio.run(handler("u",1))==1 and rows==[ROW]
def test_validate():
    with pytest.raises(ValueError): observation_validate({**ROW,"payload":{}})
def test_batch():
    with pytest.raises(ValueError): observation_batch([ROW,ROW],maximum=1)
def test_summary():
    assert observation_summary([ROW])["completed"]==1
def test_group():
    assert observation_by_action([ROW])[("Cart","add")]["count"]==1
def test_slow():
    assert observation_slow_actions([ROW],2)==(ROW,)
