import pytest
from pyweb.database import Database
from pyweb.agents import PersistentVectorIndex,VectorRecord

def test_batch_persistence_and_collection_isolation():
    db=Database("sqlite:///:memory:")
    VectorRecord.__table__.create(db.engine)
    a=PersistentVectorIndex(db,"a",2)
    b=PersistentVectorIndex(db,"b",2)
    b.put("keep",[1,0],"other")
    assert a.put_many([("x",[1,0],"X"),("y",[0,1],"Y")])==2
    assert [h["id"] for h in a.search([1,0],min_score=.5)]==["x"]
    with pytest.raises(ValueError):a.put_many([("z",[1,0],"Z"),("bad",[0,0],"bad")])
    assert len(a.search([1,0]))==2
    assert a.clear()==2
    assert a.search([1,0])==[]
    assert b.search([1,0])[0]["id"]=="keep"
    db.engine.dispose()
