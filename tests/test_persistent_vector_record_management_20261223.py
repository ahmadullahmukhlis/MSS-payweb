
import pytest
from pyweb.agents import PersistentVectorIndex, VectorRecord
from pyweb.database import Database

def test_persistent_record_operations():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    try:
        index=PersistentVectorIndex(db,"a",2,max_records=3)
        other=PersistentVectorIndex(db,"b",2)
        index.put_many([("a",[1,0],"one"),("b",[0,1],"two")])
        assert index.record("a")=={"id":"a","vector":[1,0],"text":"one"}
        assert index.records(["b","missing"])["missing"] is None
        assert index.missing_records(["a","missing"])==("missing",)
        assert index.keys_page(limit=1)=={"keys":("a",),"next_cursor":"a"}
        assert index.remaining_search_capacity()==1
        assert index.replace_text("a","changed")
        assert index.replace_vector("a",[0,1])
        assert index.score_record("a",[0,1])==pytest.approx(1)
        assert index.copy_record_to("a",other,new_key="copy")=="copy"
        assert other.record("copy")["text"]=="changed"
        assert index.remove_many(["a","b"])==2
        assert other.count()==1
    finally:
        db.dispose()
