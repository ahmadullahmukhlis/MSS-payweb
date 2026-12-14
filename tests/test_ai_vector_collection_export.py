import pytest
from pyweb.database import Database
from pyweb.agents import PersistentVectorIndex,VectorRecord
from pyweb.ai_vector_collection_export import export_collection
def test_export():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    PersistentVectorIndex(db,"a",2).put("doc",[1,0],"private")
    policy=lambda actor,name,action:actor==name
    assert export_collection(db,"a",actor="a",authorize=policy)[0]["text"]=="private"
    with pytest.raises(PermissionError):export_collection(db,"a",actor="b",authorize=policy)
    with pytest.raises(ValueError):export_collection(db,"a",actor="a",authorize=policy,max_bytes=1)
