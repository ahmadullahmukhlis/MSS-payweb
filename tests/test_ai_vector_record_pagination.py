import pytest
from pyweb.database import Database
from pyweb.agents import PersistentVectorIndex,VectorRecord
from pyweb.ai_vector_record_pagination import record_page
def test_page():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    index=PersistentVectorIndex(db,"a",2)
    for key in ("x","y"):index.put(key,[1,0],"hello")
    policy=lambda actor,name,action:actor==name
    first=record_page(db,"a",actor="a",authorize=policy,limit=1)
    assert first=={"items":[{"id":"x","characters":5}],"next_cursor":"x"}
    with pytest.raises(PermissionError):record_page(db,"a",actor="b",authorize=policy)
