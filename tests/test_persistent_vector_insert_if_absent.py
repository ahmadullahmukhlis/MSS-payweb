import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.agents import VectorRecord,PersistentVectorIndex

def test_insert_only():
    engine=create_engine("sqlite://")
    VectorRecord.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s:
                with s.begin():
                    yield s
    a=PersistentVectorIndex(DB(),"first",2)
    b=PersistentVectorIndex(DB(),"second",2)
    assert a.insert_if_absent("key",[3,4],"original")
    assert not a.insert_if_absent("key",[1,0],"replacement")
    assert a.record("key")["text"]=="original"
    assert a.record("key")["vector"]==pytest.approx([0.6,0.8])
    assert b.insert_if_absent("key",[1,0],"other")
    with pytest.raises(ValueError):a.insert_if_absent("bad",[0,0],"x")
    with pytest.raises(ValueError):a.insert_if_absent(" ",[1,0],"x")
    assert a.count()==1
