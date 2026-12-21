import pytest
from contextlib import contextmanager
from pyweb import event_consumer_checkpoint as c
A=c.ConsumerCheckpoint("a",1);B=c.ConsumerCheckpoint("b",2)
def test_offset():
    assert c.checkpoint_require_offset(A,2)==2
    with pytest.raises(ValueError): c.checkpoint_require_offset(A,3)
def test_changes(): assert c.checkpoint_fleet_changes([A],[A.advance(2),B])["advanced"]=={"a":1}
def test_lagging(): assert c.checkpoint_lagging([A,B],2)==("a",)
def test_ready(): assert c.checkpoint_fleet_ready([B],2)
def test_floor(): assert c.checkpoint_retention_floor([A,B],keep=1)==0
def test_batch(): assert c.checkpoint_next_batch(A,[(2,"x"),(3,"y")],size=1)==((2,"x"),)
def test_transaction():
    calls=[]
    class DB:
        @contextmanager
        def transaction(self): yield "s"
    assert c.consume_checkpointed_transaction(DB(),A,[(2,"x")],lambda s,v:calls.append(v),lambda s,v:calls.append(v.offset))==A.advance(2)
    assert calls==["x",2]
def test_report(): assert c.checkpoint_fleet_report([A,B],2)["total_lag"]==1
def test_require():
    with pytest.raises(ValueError): c.checkpoint_require_consumers([A],["b"])
def test_select(): assert c.checkpoint_fleet_select([A,B],["b"])==(B,)
