from pyweb.database import Database
from pyweb.agents import PersistentVectorIndex,VectorRecord

def test_count_and_contains_use_collection_scope():
    db=Database("sqlite:///:memory:")
    VectorRecord.__table__.create(db.engine)
    a=PersistentVectorIndex(db,"a",2);b=PersistentVectorIndex(db,"b",2)
    a.put("one",[1,0],"one")
    b.put("two",[0,1],"two")
    assert a.count()==1 and b.count()==1
    assert a.contains("one") and not a.contains("two")
    a.remove("one")
    assert a.count()==0 and b.count()==1
    db.engine.dispose()
